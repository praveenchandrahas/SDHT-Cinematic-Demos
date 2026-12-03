"""Generate takes for a generated window (timeline.GENERATED) from its end frames, within a spending cap.

usage: python3 tools/generate.py NAME --anchors DIR --out DIR [--takes 1] [--dry-run]

Reads the window's manifest (written by tools/anchors.py and given a model, request and prompt), sends the first and
last frame with the prompt to the model, and saves each take as OUT/NAME-tN.mp4. Every take is recorded in the
manifest (sha256, size, the response's metadata without the video, the estimated cost) and the spend is added up
there. A take is not requested if its estimated cost would take the spend past the manifest's budget_usd.

The API key comes from GEMINI_API_KEY, or else from ~/.config/gemini-api-key; it is sent only to Google, in a header,
and is never written anywhere. Nothing is regenerated: a build fetches the chosen take by its sha256.
"""
import argparse, base64, hashlib, json, os, sys, time, urllib.error, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
import timeline as T                      # noqa: E402

URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
# US$ per second of output, from the pricing page (aistudio.google.com/docs/pricing, read 2026-12-03); the upscaled
# tiers are billed as such. An estimate: the real bill is per output token.
PRICE_PER_S = {"gemini-omni-1.2-flash": {"360p": 0.023, "720p": 0.07, "1080p": 0.104, "4k": 0.209}}


def api_key():
    k = os.environ.get("GEMINI_API_KEY")
    if not k:
        p = os.path.expanduser("~/.config/gemini-api-key")
        k = open(p).read().strip() if os.path.exists(p) else ""
    return k or sys.exit("no API key: set GEMINI_API_KEY or write it to ~/.config/gemini-api-key")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def strip_data(x):
    """The response without its base64 video, for the manifest."""
    if isinstance(x, dict):
        return {k: ("<%d base64 chars>" % len(v) if k == "data" and isinstance(v, str) else strip_data(v)) for k, v in x.items()}
    if isinstance(x, list):
        return [strip_data(v) for v in x]
    return x


def find_video(x):
    """The first {data, mime_type: video/...} or {uri} under the response."""
    if isinstance(x, dict):
        if str(x.get("mime_type", x.get("mimeType", ""))).startswith("video/") and (x.get("data") or x.get("uri")):
            return x
        for v in x.values():
            r = find_video(v)
            if r:
                return r
    if isinstance(x, list):
        for v in x:
            r = find_video(v)
            if r:
                return r
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--anchors", required=True, help="where tools/anchors.py wrote the PNGs")
    ap.add_argument("--out", required=True)
    ap.add_argument("--takes", type=int, default=1)
    ap.add_argument("--dry-run", action="store_true", help="print the request (without images) and the estimate")
    a = ap.parse_args()
    win = {g["name"]: g for g in T.GENERATED}[a.name]
    mpath = os.path.join(ROOT, win["manifest"])
    man = json.load(open(mpath))
    req = man["request"]
    dur = float(req["duration"].rstrip("s"))
    est = round(dur * PRICE_PER_S[man["model"]][req["resolution"]], 3)
    imgs = []
    for end in ("first", "last"):
        an = man["anchors"][end]
        b = open(os.path.join(a.anchors, an["png"]), "rb").read()
        if sha256_bytes(b) != an["png_sha256"]:
            sys.exit("%s frame %s does not match the manifest; run tools/anchors.py again" % (end, an["png"]))
        imgs.append({"type": "image", "data": base64.b64encode(b).decode(), "mime_type": "image/png"})
    body = {"model": man["model"],
            "input": imgs + [{"type": "text", "text": man["prompt"]}],
            "response_format": {"type": "video", "duration": req["duration"], "resolution": req["resolution"],
                                "aspect_ratio": req["aspect_ratio"]}}
    if a.dry_run:
        print(json.dumps(strip_data(body), indent=1))
        print("estimate per take US$%.3f; spent %.3f of %.2f" % (est, man.get("spent_usd", 0), man["budget_usd"]))
        return
    key = api_key()
    os.makedirs(a.out, exist_ok=True)
    for _ in range(a.takes):
        spent = man.get("spent_usd", 0.0)
        if spent + est > man["budget_usd"] + 1e-9:
            print("stopping: the next take (~US$%.3f) would take the spend from %.3f past the cap of %.2f" % (est, spent, man["budget_usd"]))
            break
        tid = "t%d" % (len(man["takes"]) + 1)
        print("%s: requesting %s s at %s from %s (~US$%.3f; spent so far %.3f of %.2f) ..." % (tid, dur, req["resolution"], man["model"], est, spent, man["budget_usd"]), flush=True)
        t0 = time.time()
        r = urllib.request.Request(URL, data=json.dumps(body).encode(), method="POST",
                                   headers={"Content-Type": "application/json", "x-goog-api-key": key})
        take = dict(id=tid, requested=time.strftime("%Y-%m-%dT%H:%M:%S%z"), cost_usd_estimate=est)
        try:
            with urllib.request.urlopen(r, timeout=1800) as resp:
                res = json.load(resp)
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:2000]
            take.update(error="HTTP %d: %s" % (e.code, msg), cost_usd_estimate=0.0)
            man["takes"].append(take)
            json.dump(man, open(mpath, "w"), indent=1)
            sys.exit("%s failed: HTTP %d\n%s" % (tid, e.code, msg))
        take["seconds"] = round(time.time() - t0, 1)
        v = find_video(res)
        if not v or not v.get("data"):
            take.update(error="no inline video in the response", response=strip_data(res))
            man["takes"].append(take)
            man["spent_usd"] = round(spent + est, 3)                 # assume it was billed
            json.dump(man, open(mpath, "w"), indent=1)
            sys.exit("%s: no inline video in the response; recorded in the manifest" % tid)
        mp4 = base64.b64decode(v["data"])
        path = os.path.join(a.out, "%s-%s.mp4" % (a.name, tid))
        open(path, "wb").write(mp4)
        take.update(file=os.path.basename(path), sha256=sha256_bytes(mp4), bytes=len(mp4), response=strip_data(res), verdict=None)
        man["takes"].append(take)
        man["spent_usd"] = round(spent + est, 3)
        json.dump(man, open(mpath, "w"), indent=1)
        print("%s: %s (%d bytes) in %.0f s; spent now ~US$%.3f" % (tid, path, len(mp4), take["seconds"], man["spent_usd"]), flush=True)


if __name__ == "__main__":
    main()

"""The end frames of a generated window (timeline.GENERATED), as the model will see them.

usage: python3 tools/anchors.py NAME --frames DIR --out DIR [--keep-drop]

For the window NAME, takes the rendered EXR at its start (t0) and end (t1) from DIR/<scene>/, applies exactly the
picture the SDR master gets (assemble.to_sdr8, after the same 10,000-nit clip), removes the drop (it is composited
back later as its own built layer, so the model must not draw one), and writes:
  OUT/NAME-first.png, OUT/NAME-last.png     what goes to the model
  OUT/NAME-first-drop.png, ...-last-drop.png the same frames with the drop, for review
  OUT/NAME-first-mask.png, ...-last-mask.png the pixels inpainted
It then records the anchors (scene, frame, film time, sha256 of the EXR and of the PNG) in the window's manifest,
creating the manifest if it does not exist yet. Nothing is sent anywhere.
"""
import argparse, hashlib, json, os, sys
import numpy as np
import cv2
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import timeline as T                      # noqa: E402
import exr_preview                        # noqa: E402
from assemble import to_sdr8              # noqa: E402


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def drop_mask(sdr8):
    """The drop: a small, much brighter blob than its surroundings, near the middle of the frame (where the camera
    keeps it). Returns a dilated mask, 255 where it is."""
    g = cv2.cvtColor(sdr8, cv2.COLOR_RGB2GRAY).astype(np.int16)
    local = cv2.medianBlur(g.astype(np.uint8), 31).astype(np.int16)
    core = (g - local) > 35                                              # the drop itself
    halo = (g - local) > 2                                               # and its glow
    m = core.astype(np.uint8)
    h, w = m.shape
    box = np.zeros_like(m)
    box[int(h * 0.25):int(h * 0.95), int(w * 0.3):int(w * 0.7)] = 1        # the drop rides centre to low-centre
    m &= box
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] <= 0.002 * h * w:                     # a point or a streak, never a region
            keep[lab == i] = 1
    grown = cv2.dilate(keep, np.ones((61, 61), np.uint8)) & halo.astype(np.uint8)   # the glow around each kept blob
    return cv2.dilate((keep | grown) * 255, np.ones((9, 9), np.uint8))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--frames", required=True, help="the rendered frames, one folder per scene")
    ap.add_argument("--out", required=True)
    ap.add_argument("--keep-drop", action="store_true", help="send the frames with the drop in them")
    a = ap.parse_args()
    win = {g["name"]: g for g in T.GENERATED}.get(a.name) or sys.exit("no generated window %r in timeline.GENERATED" % a.name)
    os.makedirs(a.out, exist_ok=True)
    anchors = {}
    for end, t in (("first", win["t0"]), ("last", win["t1"])):
        scene = win["over"]
        f = T.scene_frame(scene, t)
        exr = os.path.join(a.frames, scene, "%s_%s_%04d.exr" % (scene, T.SCENES[scene][2], f))
        nits = np.minimum(np.maximum(exr_preview.read(exr)[..., :3] * 100.0, 0), 10000.0)
        sdr = to_sdr8(nits)
        base = os.path.join(a.out, "%s-%s" % (a.name, end))
        cv2.imwrite(base + "-drop.png", cv2.cvtColor(sdr, cv2.COLOR_RGB2BGR))
        mask = drop_mask(sdr)
        cv2.imwrite(base + "-mask.png", mask)
        clean = sdr if a.keep_drop else cv2.inpaint(sdr, mask, 9, cv2.INPAINT_TELEA)
        cv2.imwrite(base + ".png", cv2.cvtColor(clean, cv2.COLOR_RGB2BGR))
        anchors[end] = dict(scene=scene, frame=f, film_time=t, exr=os.path.basename(exr), exr_sha256=sha256(exr),
                            png=os.path.basename(base + ".png"), png_sha256=sha256(base + ".png"),
                            drop_removed=not a.keep_drop, drop_pixels=int((mask > 0).sum()))
        print("%s: %s frame %d (%.2f s) -> %s, drop mask %d px" % (end, scene, f, t, base + ".png", anchors[end]["drop_pixels"]))
    path = os.path.join(ROOT, win["manifest"])
    man = json.load(open(path)) if os.path.exists(path) else dict(name=a.name, model=None, prompt=None, takes=[], chosen=None)
    man["anchors"] = anchors
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(man, open(path, "w"), indent=1)
    print("anchors recorded in", os.path.relpath(path, ROOT))


if __name__ == "__main__":
    main()

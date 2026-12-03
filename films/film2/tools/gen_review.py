"""Score the takes of a generated window against the rendered film, before anyone watches them.

usage: python3 tools/gen_review.py NAME --frames DIR --anchors DIR --takes DIR [--take t1] --out DIR

For each take (or one), prints and records in the manifest:
  probe      size, frame rate, frames, duration, audio
  ends       how far the take's first and last frames are from the end frames it was given, in stops (mean absolute
             log2 of the luminance ratio, on blurred quarter-size frames) and as structural similarity
  zoom       the camera's rate of approach (the radial part of the optical flow, per frame) just inside each end of
             the take, against the rendered frames just outside it: a hitch shows as a jump
  flicker    the largest frame-to-frame change in mean light inside the take, against the rendered stretch it replaces
  flashes    the flash count of assemble.py, over the take converted to nits
and writes OUT/NAME-tN-sheet.jpg (12 frames of the take over the rendered frames at the same times) and
OUT/NAME-tN-ends.jpg (each end of the take beside its end frame). Pass marks are in PASS.
"""
import argparse, json, os, subprocess, sys
import numpy as np
import cv2
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import timeline as T                      # noqa: E402
import exr_preview                        # noqa: E402
from assemble import to_sdr8, flash_count, SDR_PEAK   # noqa: E402

PASS = dict(end_stops=0.25, end_ssim=0.6, zoom_ratio=(0.85, 1.15), flicker_ratio=1.5, flashes=3.0)
W, H = 1920, 1080


def sdr8_to_nits(rgb8):
    """The exact inverse of assemble.to_sdr8 (below its clip at 255)."""
    v = (rgb8.astype(np.float32) / 255.0) ** 2.4
    v = np.minimum(v, 0.9999)
    x = np.where(v < 0.75, v, 0.75 - 0.9 * np.log(1 - (v - 0.75) / 0.25))
    return x * SDR_PEAK


def lum(rgb):
    return rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722


def rendered(scene, frame, frames_dir):
    p = os.path.join(frames_dir, scene, "%s_%s_%04d.exr" % (scene, T.SCENES[scene][2], frame))
    nits = np.minimum(np.maximum(exr_preview.read(p)[..., :3] * 100.0, 0), 10000.0)
    return to_sdr8(nits)


def decode(path):
    meta = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                                     capture_output=True, text=True, check=True).stdout)
    vs = [s for s in meta["streams"] if s["codec_type"] == "video"][0]
    num, den = vs["r_frame_rate"].split("/")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={W}:{H}:flags=lanczos,format=rgb24",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    probe = dict(width=int(vs["width"]), height=int(vs["height"]), fps=round(int(num) / int(den), 3),
                 frames=len(frames), duration=float(meta["format"]["duration"]),
                 audio=any(s["codec_type"] == "audio" for s in meta["streams"]))
    return frames, probe


def small_gray(rgb8):
    return cv2.GaussianBlur(cv2.resize(cv2.cvtColor(rgb8, cv2.COLOR_RGB2GRAY), (W // 4, H // 4), interpolation=cv2.INTER_AREA), (5, 5), 0)


def stops(a8, b8):
    la = cv2.GaussianBlur(cv2.resize(lum(sdr8_to_nits(a8)), (W // 4, H // 4), interpolation=cv2.INTER_AREA), (9, 9), 0)
    lb = cv2.GaussianBlur(cv2.resize(lum(sdr8_to_nits(b8)), (W // 4, H // 4), interpolation=cv2.INTER_AREA), (9, 9), 0)
    return float(np.mean(np.abs(np.log2((la + 0.05) / (lb + 0.05)))))


def ssim(a8, b8):
    a, b = small_gray(a8).astype(np.float64), small_gray(b8).astype(np.float64)
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mu_a, mu_b = cv2.GaussianBlur(a, (11, 11), 1.5), cv2.GaussianBlur(b, (11, 11), 1.5)
    va = cv2.GaussianBlur(a * a, (11, 11), 1.5) - mu_a ** 2
    vb = cv2.GaussianBlur(b * b, (11, 11), 1.5) - mu_b ** 2
    cov = cv2.GaussianBlur(a * b, (11, 11), 1.5) - mu_a * mu_b
    m = ((2 * mu_a * mu_b + c1) * (2 * cov + c2)) / ((mu_a ** 2 + mu_b ** 2 + c1) * (va + vb + c2))
    return float(m.mean())


def zoom_rate(a8, b8):
    """Mean radial flow per pixel of radius from a to b: > 0 means the picture expands (the camera approaches)."""
    a, b = small_gray(a8), small_gray(b8)
    flow = cv2.calcOpticalFlowFarneback(a, b, None, 0.5, 4, 21, 3, 7, 1.5, 0)
    h, w = a.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    rx, ry = x - w / 2, y - h / 2
    r2 = rx * rx + ry * ry
    ok = r2 > (0.1 * h) ** 2
    return float(np.median(((flow[..., 0] * rx + flow[..., 1] * ry) / np.maximum(r2, 1))[ok]))


def review(name, tid, frames_dir, anchors_dir, takes_dir, out, man):
    win = {g["name"]: g for g in T.GENERATED}[name]
    scene, t0, t1 = win["over"], win["t0"], win["t1"]
    take = {t["id"]: t for t in man["takes"]}[tid]
    clip, probe = decode(os.path.join(takes_dir, take["file"]))
    first = cv2.cvtColor(cv2.imread(os.path.join(anchors_dir, man["anchors"]["first"]["png"])), cv2.COLOR_BGR2RGB)
    last = cv2.cvtColor(cv2.imread(os.path.join(anchors_dir, man["anchors"]["last"]["png"])), cv2.COLOR_BGR2RGB)
    f0, f1 = T.scene_frame(scene, t0), T.scene_frame(scene, t1)
    r = {}
    r["probe"] = probe
    r["ends"] = dict(first_stops=round(stops(clip[0], first), 3), first_ssim=round(ssim(clip[0], first), 3),
                     last_stops=round(stops(clip[-1], last), 3), last_ssim=round(ssim(clip[-1], last), 3))
    # approach rate just outside and just inside each end (the take at its own frame rate, per frame)
    rd = {f: rendered(scene, f, frames_dir) for f in (f0 - 2, f0 - 1, f0, f1 - 2, f1 - 1, f1)}
    z_r0 = np.mean([zoom_rate(rd[f0 - 2], rd[f0 - 1]), zoom_rate(rd[f0 - 1], rd[f0])])
    z_g0 = np.mean([zoom_rate(clip[0], clip[1]), zoom_rate(clip[1], clip[2])])
    z_r1 = np.mean([zoom_rate(rd[f1 - 2], rd[f1 - 1]), zoom_rate(rd[f1 - 1], rd[f1])])
    z_g1 = np.mean([zoom_rate(clip[-3], clip[-2]), zoom_rate(clip[-2], clip[-1])])
    # the take is retimed to fill the window: one film frame covers `speed` take frames
    speed = (len(clip) - 1) / ((t1 - t0) * T.FPS)
    r["retime"] = round(speed, 3)
    scale = 1.0 / speed
    r["zoom"] = dict(rendered_in=round(float(z_r0), 5), take_in=round(float(z_g0 / scale), 5),
                     rendered_out=round(float(z_r1), 5), take_out=round(float(z_g1 / scale), 5),
                     ratio_in=round(float(z_g0 / scale / z_r0), 2) if abs(z_r0) > 1e-5 else None,
                     ratio_out=round(float(z_g1 / scale / z_r1), 2) if abs(z_r1) > 1e-5 else None)
    lg = np.array([float(lum(sdr8_to_nits(f)).mean()) for f in clip])
    ren_t = [T.scene_frame(scene, t0 + k / T.FPS) for k in range(int(round((t1 - t0) * T.FPS)) + 1)]
    lr = np.array([float(lum(sdr8_to_nits(rendered(scene, f, frames_dir))).mean()) for f in ren_t[::4]])
    lg_film = np.interp(np.arange(int(round((t1 - t0) * T.FPS)) + 1) * speed, np.arange(len(lg)), lg)
    r["flicker"] = dict(take_max_step_nits=round(float(np.max(np.abs(np.diff(lg_film)))), 2),
                        rendered_max_step_nits=round(float(np.max(np.abs(np.diff(lr))) / 4), 2))
    r["flashes_per_s"] = flash_count(lg_film, T.FPS)
    zi, zo = r["zoom"]["ratio_in"], r["zoom"]["ratio_out"]
    lo, hi = PASS["zoom_ratio"]
    r["pass"] = dict(
        first_end=r["ends"]["first_stops"] <= PASS["end_stops"] and r["ends"]["first_ssim"] >= PASS["end_ssim"],
        last_end=r["ends"]["last_stops"] <= PASS["end_stops"] and r["ends"]["last_ssim"] >= PASS["end_ssim"],
        motion_in=zi is not None and lo <= zi <= hi, motion_out=zo is None or lo <= zo <= hi,
        flicker=r["flicker"]["take_max_step_nits"] <= PASS["flicker_ratio"] * max(r["flicker"]["rendered_max_step_nits"], 0.5),
        flashes=r["flashes_per_s"] <= PASS["flashes"])
    # pictures: 12 moments, take above rendered; and the two ends side by side
    os.makedirs(out, exist_ok=True)
    idx = np.linspace(0, len(clip) - 1, 12).round().astype(int)
    tops = [cv2.resize(clip[i], (320, 180)) for i in idx]
    bots = [cv2.resize(rendered(scene, T.scene_frame(scene, t0 + i / (len(clip) - 1) * (t1 - t0)), frames_dir), (320, 180)) for i in idx]
    sheet = np.vstack([np.hstack(tops[:6]), np.hstack(bots[:6]), np.hstack(tops[6:]), np.hstack(bots[6:])])
    cv2.imwrite(os.path.join(out, "%s-%s-sheet.jpg" % (name, tid)), cv2.cvtColor(sheet, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])
    ends = np.vstack([np.hstack([cv2.resize(first, (640, 360)), cv2.resize(clip[0], (640, 360))]),
                      np.hstack([cv2.resize(clip[-1], (640, 360)), cv2.resize(last, (640, 360))])])
    cv2.imwrite(os.path.join(out, "%s-%s-ends.jpg" % (name, tid)), cv2.cvtColor(ends, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--frames", required=True)
    ap.add_argument("--anchors", required=True)
    ap.add_argument("--takes", required=True)
    ap.add_argument("--take")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    win = {g["name"]: g for g in T.GENERATED}[a.name]
    mpath = os.path.join(ROOT, win["manifest"])
    man = json.load(open(mpath))
    for t in man["takes"]:
        if t.get("file") and (a.take is None or t["id"] == a.take):
            r = review(a.name, t["id"], a.frames, a.anchors, a.takes, a.out, man)
            t["review"] = r
            print(t["id"], json.dumps(r, indent=1))
    json.dump(man, open(mpath, "w"), indent=1)


if __name__ == "__main__":
    main()

"""The picture of the showcase reel, drawn from score.py's events: the preview cut (M1) and the 2D movements.

usage:
  python3 picture.py output/picture.mkv [--from 0 --to 410] [--res 1920x1080] [--ss 1]
  python3 picture.py --stills 30,100,180 [--res 1920x1080]          (PNGs in output/stills)

SDR Rec.709 (BT.1886), 8-bit H.264 for the preview. --ss 2 draws at twice the size and scales down once (the final
crispness route for the 2D movements). The Shape movement's sand carries state from frame to frame, so a render must
start at the beginning of a movement (the --from value is moved back to one).

What is final in spirit and what is a stand-in:
- Threshold, Line, Shape, Colour and the rings are the 2D movements as designed (numpy and OpenCV).
- Flight, Night and Weight are 2D stand-ins for the Blender scenes still to come (M3): same timing, framing, light
  and events, so sound and picture can be judged together now.
- The title is a 2D stand-in for film II's rendered title, which the final cut reuses unchanged.
"""
import argparse, math, os, subprocess, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
import score as S

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
GAMMA = 2.4


def lin(c):
    """Display-referred colour (0..1, BT.1886) to linear light."""
    return np.power(np.asarray(c, np.float32), GAMMA)


def enc(x):
    return np.power(np.clip(x, 0, 1), 1 / GAMMA)


class Frame:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.cache = {}
        self.sand = None
        self.marble = None

    # -------------------------------------------------------------- 0-75 s: the line, the strings
    def strings(self, t):
        W, H = self.W, self.H
        img = np.zeros((H, W), np.uint8)
        k = 1.0
        x = np.linspace(0, 1, 1200)
        still = float(S.smooth(*S.STILL, t))
        x0p, y0p, L = self.plate_geom()                 # the plate the strings become
        x1p, y1p = x0p + L, y0p + L
        energy = 0.0
        for s in range(10):
            ta = S.STRING_APPEAR.get(s)
            if ta is None or t < ta:
                continue
            f = S.STRING_F[s]
            y = np.zeros_like(x)
            for e in S.PLUCKS:
                if e["s"] != s or e["t"] > t:
                    continue
                tau = t - e["t"]
                for n in range(1, 9):
                    fv = n * 0.9 * (f / 220.0) ** 0.35          # the motion, slowed down so the eye can follow it
                    dec = math.exp(-tau * (0.7 + 0.35 * n) * (f / 220.0) ** 0.3)
                    if dec < 0.003:
                        continue
                    a = 0.04 * H * e["a"] * math.sin(n * math.pi * e["u"]) / n ** 1.6 * dec
                    y += a * np.sin(n * math.pi * x) * math.cos(2 * math.pi * fv * tau)
                    energy += abs(a) / H
            # where it is on screen: the line draws in from the left (string 5), the rest grow out from their first pluck
            if s == 5 and t < S.LINE_DRAW[1]:
                reach = (t - S.LINE_DRAW[0]) / (S.LINE_DRAW[1] - S.LINE_DRAW[0])
                m = x <= reach
            else:
                first = min((e for e in S.PLUCKS if e["s"] == s), key=lambda e: e["t"])["u"] if s != 5 else 0.5
                half = float(S.smooth(ta, ta + 0.9, t)) if s != 5 else 1.0
                m = np.abs(x - first) <= half * 1.01
            if not m.any():
                continue
            v = S.STRING_V[s] * H
            # falling still: the top and bottom strings become the plate's edges; the others fade
            px = x * W
            if still > 0:
                tgt = y0p if s == 9 else (y1p if s == 0 else None)
                px = px * (1 - still) + (x0p + x * L) * still
                if tgt is not None:
                    v = v * (1 - still) + tgt * still
                else:
                    k = 1.0 - still
            else:
                k = 1.0
            pts = np.stack([px[m], v + y[m] * (1 - still)], 1)
            bright = int(255 * min(1.0, 0.55 + 0.45 * k) * (k if still > 0 and s not in (0, 9) else 1.0))
            cv2.polylines(img, [np.round(pts * 16).astype(np.int32)], False, bright, 1, cv2.LINE_AA, shift=4)
        if still > 0.6:                                  # the plate's sides draw in
            g = float(S.smooth(S.STILL[0] + 3.0, S.STILL[1], t))
            for xx in (x0p, x1p):
                cv2.line(img, (int(xx * 16), int(y0p * 16)), (int(xx * 16), int((y0p + g * L) * 16)), 255, 1, cv2.LINE_AA, shift=4)
        out = img.astype(np.float32) / 255
        glow = cv2.GaussianBlur(out, (0, 0), 2.5 * H / 1080)
        col = lin((1.0, 0.93, 0.82))
        return (out[..., None] * col * 0.85 + glow[..., None] * col * (0.18 + 0.6 * min(energy, 0.4)))

    # -------------------------------------------------------------- 75-135 s: the plate and the sand
    def plate_geom(self):
        H, W = self.H, self.W
        L = 0.80 * H                                    # high in the frame: the caption sits below it
        return (W - L) / 2, 0.035 * H, L

    def plate_base(self):
        if "plate" not in self.cache:
            H, W = self.H, self.W
            x0, y0, L = self.plate_geom()
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            u, v = (xx - x0) / L, (yy - y0) / L
            inside = ((u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)).astype(np.float32)
            rng = np.random.default_rng(3)
            brush = cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), sigmaX=40 * H / 1080, sigmaY=0.6)
            rake = 0.6 + 0.4 * np.clip(1.2 - 0.8 * u - 0.5 * v, 0, 1)       # raking light from the upper left
            steel = lin((0.11, 0.115, 0.125)) * (rake * (1 + 0.25 * brush / (brush.std() + 1e-6)))[..., None]
            self.cache["plate"] = steel * inside[..., None]
        return self.cache["plate"]

    def mode(self, fg, x, y):
        m, n, s = fg["m"], fg["n"], fg["sign"]
        pi = math.pi
        u = np.cos(n * pi * x) * np.cos(m * pi * y) + s * np.cos(m * pi * x) * np.cos(n * pi * y)
        ux = -n * pi * np.sin(n * pi * x) * np.cos(m * pi * y) - s * m * pi * np.sin(m * pi * x) * np.cos(n * pi * y)
        uy = -m * pi * np.cos(n * pi * x) * np.sin(m * pi * y) - s * n * pi * np.cos(m * pi * x) * np.sin(n * pi * y)
        return u, ux, uy

    def sand_step(self, t, dt):
        """Grains jump where the plate moves and drift to where it is still (the nodal lines)."""
        rng = self.sand["rng"]
        p = self.sand["p"]
        a, c = S.POUR
        if t < S.FIGURES[0]["t"]:
            return
        fg = max((f for f in S.FIGURES if f["t"] <= t), key=lambda f: f["t"])
        tau = t - fg["t"]
        exc = 0.9 * math.exp(-tau / 0.9) + 0.06
        u, ux, uy = self.mode(fg, p[:, 0], p[:, 1])
        k = 0.010 * (1 if t < S.FIGURE_END else 0.3)
        p[:, 0] += dt * (-k * u * ux) + exc * np.abs(u) * 0.012 * rng.standard_normal(len(p))
        p[:, 1] += dt * (-k * u * uy) + exc * np.abs(u) * 0.012 * rng.standard_normal(len(p))
        np.clip(p, 0.002, 0.998, out=p)

    def shape(self, t, dt):
        H, W = self.H, self.W
        x0, y0, L = self.plate_geom()
        if self.sand is None:
            rng = np.random.default_rng(9)
            n = int(160000 * (H / 1080) ** 2)
            r = np.sqrt(rng.random(n)) * 0.47
            a = rng.random(n) * 2 * math.pi
            self.sand = dict(rng=rng, p=np.stack([0.5 + r * np.cos(a), 0.5 + r * np.sin(a)], 1).astype(np.float64),
                             order=rng.random(n))
        self.sand_step(t, dt)
        img = self.plate_base().copy()
        appear = float(S.smooth(S.STILL[0] + 3.0, S.STILL[1] + 1.0, t))
        img *= appear
        a, c = S.POUR
        poured = np.clip((t - a) / (c - a), 0, 1)
        p = self.sand["p"]
        vis = self.sand["order"] < poured
        if t < c:                                       # still landing: gathered towards the middle
            q = 0.5 + (p[vis] - 0.5) * (0.25 + 0.75 * float(S.smooth(a, c + 0.6, t)))
        else:
            q = p[vis]
        ix = np.clip((x0 + q[:, 0] * L).astype(np.int64), 0, W - 1)
        iy = np.clip((y0 + q[:, 1] * L).astype(np.int64), 0, H - 1)
        cnt = np.bincount(iy * W + ix, minlength=W * H).reshape(H, W).astype(np.float32)
        cover = 1 - np.exp(-cnt * 0.55)
        sandc = lin((0.93, 0.90, 0.84))
        img = img * (1 - cover[..., None]) + sandc * cover[..., None]
        # the water floods in from the left at the end
        w0, w1 = S.WATER_IN
        if t > w0:
            k = float(S.smooth(w0, w1, t))
            xx = np.arange(W, dtype=np.float32)[None, :]
            yy = np.arange(H, dtype=np.float32)[:, None]
            edge = k * W * 1.15 - 0.15 * W + 0.02 * W * np.sin(yy / H * 9 + t * 3)
            wet = np.clip((edge - xx) / (0.03 * W), 0, 1)
            img = img * (1 - 0.85 * wet[..., None]) + lin(S.WATER_RGB) * 0.85 * wet[..., None]
        return img

    # -------------------------------------------------------------- 135-205 s: inks on water (marbling)
    def marble_ops(self):
        ops = []
        for e in S.DROPS:
            col = (0.92, 0.92, 0.90) if e["ink"] < 0 else S.INKS[e["ink"]][1]
            ops.append(dict(kind="drop", t0=e["t"], t1=e["t"] + S.DROP_GROW, c=np.array([e["x"], e["y"]]), r=e["r"], col=col))
        for st in S.STROKES:
            ops.append(dict(kind="comb", t0=st["t"], t1=st["t"] + st["d"], **{k: st[k] for k in ("ang", "spacing", "z", "c", "phase") if k in st}))
        return sorted(ops, key=lambda o: o["t0"])

    @staticmethod
    def apply(op, P, k):
        """One marbling operation at strength k (0..1) on points P (n, 2). Area-preserving, as in ebru (after
        Jaffer and Lu, 'Mathematical marbling')."""
        if op["kind"] == "drop":
            r = op["r"] * math.sqrt(k)
            d = P - op["c"]
            d2 = np.maximum((d * d).sum(1), 1e-12)
            return op["c"] + d * np.sqrt(1 + r * r / d2)[:, None]
        a = math.radians(op["ang"])
        M = np.array([math.cos(a), math.sin(a)])
        Nn = np.array([-M[1], M[0]])
        s = op["spacing"]
        # the tines' pull, smooth across each tine (a soft feather rather than a sawtooth): 1 on a tine, falling
        # away between tines, sharper for smaller c
        q = max(1.0, s / (2.5 * op["c"]))
        w = ((1 + np.cos(2 * math.pi * (P @ Nn + op.get("phase", 0.0)) / s)) / 2) ** q
        return P + (op["z"] * k * w)[:, None] * M

    def apply_refined(self, op, P, k, maxlen):
        Q = self.apply(op, P, k)
        for _ in range(6):
            seg = np.linalg.norm(np.roll(Q, -1, 0) - Q, axis=1)
            long = np.nonzero(seg > maxlen)[0]
            if len(long) == 0 or len(P) > 200000:
                break
            mid = 0.5 * (P[long] + P[(long + 1) % len(P)])
            P = np.insert(P, long + 1, mid, axis=0)
            Q = self.apply(op, P, k)
        return P, Q

    def colour(self, t):
        H, W = self.H, self.W
        if self.marble is None:
            self.marble = dict(ops=self.marble_ops(), done=0, polys=[])
        st = self.marble
        maxlen = 1.2 / H
        ops = st["ops"]
        while st["done"] < len(ops) and ops[st["done"]]["t1"] <= t:      # finished operations are baked in
            op = ops[st["done"]]
            st["polys"] = [(col, self.apply_refined(op, P, 1.0, maxlen)[1]) for col, P in st["polys"]]
            if op["kind"] == "drop":
                a = np.linspace(0, 2 * math.pi, 900, endpoint=False)
                st["polys"].append((op["col"], op["c"] + op["r"] * np.stack([np.cos(a), np.sin(a)], 1)))
            st["done"] += 1
        polys = list(st["polys"])
        for op in ops[st["done"]:]:                                       # the ones in progress, at their strength
            if op["t0"] > t:
                break
            k = float(S.smooth(op["t0"], op["t1"], t)) if op["kind"] == "comb" else 1 - (1 - (t - op["t0"]) / (op["t1"] - op["t0"])) ** 2.2
            polys = [(col, self.apply_refined(op, P, k, maxlen)[1]) for col, P in polys]
            if op["kind"] == "drop":
                a = np.linspace(0, 2 * math.pi, 900, endpoint=False)
                polys.append((op["col"], op["c"] + op["r"] * math.sqrt(k) * np.stack([np.cos(a), np.sin(a)], 1)))
        img = np.zeros((H, W, 3), np.uint8)
        img[:] = (np.array(S.WATER_RGB) * 255).astype(np.uint8)
        for col, P in polys:
            pts = np.round(P * H * 8).astype(np.int32)
            cv2.fillPoly(img, [pts], tuple(int(255 * c) for c in col), cv2.LINE_AA, shift=3)
        out = lin(img.astype(np.float32) / 255)
        # a faint sheen on the water's surface, from the upper left
        if "sheen" not in self.cache:
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            self.cache["sheen"] = (0.92 + 0.08 * np.clip(1.3 - xx / W - yy / H, 0, 1))[..., None]
        return out * self.cache["sheen"]

    # -------------------------------------------------------------- 205-270 s: the flock at sunset (stand-in)
    def dir_to_px(self, az, el):
        u = 0.5 + np.asarray(az) / (2 * S.SCREEN_HALF_AZ)
        v = 0.5 - (np.asarray(el) - S.SCREEN_EL0) / (2 * S.SCREEN_HALF_EL)
        return u * self.W, v * self.H

    def sky(self, t, night=0.0):
        H, W = self.H, self.W
        h, w = H // 4, W // 4
        vv = (np.arange(h, dtype=np.float32)[:, None] + 0.5) / h
        uu = (np.arange(w, dtype=np.float32)[None, :] + 0.5) / w
        el = S.SCREEN_EL0 + (0.5 - vv) * 2 * S.SCREEN_HALF_EL
        az = (uu - 0.5) * 2 * S.SCREEN_HALF_AZ
        k = float(S.smooth(*S.SUN["t"], t))
        sun_el = S.SUN["el"][0] * (1 - k) + S.SUN["el"][1] * k
        dusk = float(S.smooth(255.0, 272.0, t))
        hi = np.clip(el / 30.0, 0, 1)
        top = lin((0.10, 0.16, 0.42)) * (1 - 0.6 * dusk)
        mid = lin((0.85, 0.38, 0.30)) * (1 - 0.8 * dusk)
        low = lin((1.0, 0.62, 0.20)) * (1 - 0.85 * dusk)
        g = np.where(hi[..., None] < 0.25, low + (mid - low) * (hi[..., None] / 0.25), mid + (top - mid) * np.clip((hi[..., None] - 0.25) / 0.75, 0, 1) ** 0.7)
        dd = np.sqrt(((az - S.SUN["az"]) * 0.8) ** 2 + (el - sun_el) ** 2)
        glow = (0.9 * np.exp(-dd / 6.0) + 0.5 * np.exp(-dd / 1.6)) * (1 - dusk)
        g = g + glow[..., None] * lin((1.0, 0.72, 0.35))
        nightc = lin((0.035, 0.05, 0.13)) * (0.6 + 0.4 * (1 - hi[..., None]))
        g = g * (1 - night) + nightc * night
        g = np.broadcast_to(g, (h, w, 3)).astype(np.float32)
        return cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC), sun_el

    def ground(self, t, night=0.0):
        """The land below the horizon, and the trees the flock settles in (left)."""
        H, W = self.H, self.W
        if "ground" not in self.cache:
            rng = np.random.default_rng(13)
            _, vh = self.dir_to_px(0, 0)
            xs = np.arange(W)
            n1 = cv2.GaussianBlur(rng.standard_normal((1, W)).astype(np.float32), (0, 0), sigmaX=W / 40)[0]
            hill = vh + 0.012 * H - 0.02 * H * n1 / (np.abs(n1).max() + 1e-6)
            tu, _ = self.dir_to_px(-21, 0)
            trees = np.zeros(W, np.float32)
            for c in rng.normal(tu, 0.06 * W, 60):
                trees = np.maximum(trees, 0.06 * H * rng.uniform(0.5, 1.0) * np.exp(-((xs - c) / (0.012 * W)) ** 2))
            tops = hill - trees - 0.004 * H * np.abs(rng.standard_normal(W))
            yy = np.arange(H)[:, None]
            self.cache["ground"] = (yy >= tops[None, :]).astype(np.float32)
        return self.cache["ground"]

    def flight(self, t):
        H, W = self.H, self.W
        img, sun_el = self.sky(t)
        # the sun: a small disc, far brighter than anything else (clipped here in SDR; tone mapped in HDR)
        sx, sy = self.dir_to_px(S.SUN["az"], sun_el)
        cv2.circle(img, (int(sx * 8), int(sy * 8)), int(0.0105 * W * 8), (1.0, 0.95, 0.85), -1, cv2.LINE_AA, shift=3)
        az, el, sp = S.flock_at(t)
        rng = np.random.default_rng(17)
        n = int(26000 * (W / 1920))
        # a murmuration is a dense, folding sheet: points on a thin warped disc, not a cloud of noise
        r = np.sqrt(rng.random(n))
        a0 = rng.random(n) * 2 * math.pi
        P = np.stack([r * np.cos(a0), 0.5 * r * np.sin(a0), 0.08 * rng.standard_normal(n)], 1)
        w = 0.35 * t
        Q = P + 0.45 * np.sin(1.7 * P[:, [1, 2, 0]] + np.array([w, 1.3 * w, 0.7 * w]))
        th = 0.25 * t
        x = Q[:, 0] * math.cos(th) - Q[:, 2] * math.sin(th)
        y = Q[:, 1] + 0.25 * np.sin(1.1 * Q[:, 0] + 0.6 * t)
        baz, bel = az + 0.55 * sp * x, el + 0.55 * sp * y
        px, py = self.dir_to_px(baz, bel)
        ok = (px >= 0) & (px < W - 1) & (py >= 0) & (py < H - 1)
        alpha = np.zeros((H, W), np.float32)
        ix, iy = px[ok].astype(np.int64), py[ok].astype(np.int64)
        np.add.at(alpha, (iy, ix), 0.45)
        if H >= 1080:
            np.add.at(alpha, (iy, ix + 1), 0.2)
        alpha = np.clip(alpha, 0, 0.95)
        img = img * (1 - alpha[..., None]) + lin((0.03, 0.025, 0.035)) * alpha[..., None]
        gnd = self.ground(t)
        img = img * (1 - gnd[..., None]) + lin((0.018, 0.012, 0.02)) * gnd[..., None]
        return img

    # -------------------------------------------------------------- 270-320 s: night (stand-in)
    def night_base(self):
        if "night" in self.cache:
            return self.cache["night"]
        H, W = self.H, self.W
        rng = np.random.default_rng(21)
        img, _ = self.sky(400.0, night=1.0)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        mx, my = 0.18 * W, 0.17 * H
        d = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2) / H
        img += (0.5 * np.exp(-d / 0.05) + 0.08 * np.exp(-d / 0.25))[..., None] * lin((0.55, 0.62, 0.8))
        cv2.circle(img, (int(mx), int(my)), int(0.022 * H), (0.62, 0.66, 0.72), -1, cv2.LINE_AA)
        moonlit = lin((0.10, 0.13, 0.22))
        # two hills, the far one lighter; the tower stands on the near one
        for k, (base, amp, shade) in enumerate([(0.50, 0.05, 0.16), (0.60, 0.07, 0.07)]):
            n1 = cv2.GaussianBlur(rng.standard_normal((1, W)).astype(np.float32), (0, 0), sigmaX=W / 10)[0]
            top = base * H - amp * H * n1 / (np.abs(n1).max() + 1e-6)
            if k == 1:
                top -= 0.10 * H * np.exp(-((np.arange(W) - S.TOWER["u"] * W) / (0.18 * W)) ** 2)
            m = (yy >= top[None, :]).astype(np.float32)
            rim = np.exp(-np.clip(yy - top[None, :], 0, None) / (0.01 * H))
            hillc = moonlit * shade * (1 + 1.5 * rim)[..., None]
            img = img * (1 - m[..., None]) + hillc * m[..., None]
            if k == 1:
                self.cache["hilltop"] = top
        # grass in the foreground: fine strokes, a little lighter where the moon catches them
        g = np.zeros((H, W), np.float32)
        for _ in range(int(9000 * (W / 1920))):
            x0 = rng.uniform(0, W)
            y0 = rng.uniform(0.66 * H, H)
            ln = rng.uniform(0.008, 0.03) * H * (y0 / H)
            cv2.line(g, (int(x0), int(y0)), (int(x0 + rng.normal(0, 0.2) * ln), int(y0 - ln)), float(rng.uniform(0.3, 1.0)), 1, cv2.LINE_AA)
        img += g[..., None] * moonlit * 0.12
        # the path: a pale band winding up from the bottom
        path = np.zeros((H, W), np.float32)
        pts = np.array([[0.52 * W + 0.06 * W * math.sin(3 * s), H * (1 - 0.40 * s)] for s in np.linspace(0, 1, 60)], np.int32)
        for i in range(len(pts) - 1):
            wdt = max(1, int(0.03 * W * (1 - i / len(pts)) ** 1.5))
            cv2.line(path, tuple(map(int, pts[i])), tuple(map(int, pts[i + 1])), 1.0, wdt, cv2.LINE_AA)
        img += cv2.GaussianBlur(path, (0, 0), 2)[..., None] * moonlit * 0.10
        # the tower
        tx, ty = S.TOWER["u"] * W, S.TOWER["v"] * H
        tw, th = 0.026 * W, 0.11 * H
        cv2.rectangle(img, (int(tx - tw / 2), int(ty)), (int(tx + tw / 2), int(ty + th)), tuple(float(c) for c in moonlit * 0.05), -1)
        roof = np.array([[tx - tw * 0.7, ty], [tx + tw * 0.7, ty], [tx, ty - 0.05 * H]], np.int32)
        cv2.fillPoly(img, [roof], tuple(float(c) for c in moonlit * 0.05), cv2.LINE_AA)
        self.cache["night"] = img
        return img

    def night(self, t):
        H, W = self.H, self.W
        img = self.night_base().copy()
        # the stream: a dark band near the bottom with moving glints of moonlight
        rng = np.random.default_rng(int(t * 24))
        for _ in range(int(80 * W / 1920)):
            x = rng.uniform(0.05, 0.95) * W
            y = 0.92 * H + 0.03 * H * math.sin(x / W * 7) + rng.normal(0, 0.004 * H)
            cv2.line(img, (int(x), int(y)), (int(x + rng.uniform(4, 14) * W / 1920), int(y)), tuple(float(c) for c in lin((0.45, 0.5, 0.65)) * rng.uniform(0.2, 0.6)), 1, cv2.LINE_AA)
        # the lantern in the tower window, flickering a little
        tx, ty = S.TOWER["u"] * W, S.TOWER["v"] * H
        fl = 0.85 + 0.15 * math.sin(t * 7.3) * math.sin(t * 3.1)
        cv2.circle(img, (int(tx), int(ty + 0.035 * H)), max(2, int(0.004 * H)), tuple(float(c) for c in lin((1.0, 0.62, 0.25)) * fl), -1, cv2.LINE_AA)
        img += self.halo(tx, ty + 0.035 * H, 0.02 * H, lin((1.0, 0.55, 0.2)) * 0.25 * fl)
        for e in S.FIREFLIES:
            k = (t - e["t"]) / e["d"]
            if 0 <= k <= 1:
                b = math.sin(math.pi * k) ** 2
                x, y = e["u"] * W + 6 * math.sin(t + e["u"] * 9) * W / 1920, e["v"] * H - 4 * k * H / 1080
                img += self.halo(x, y, 0.006 * H, lin((0.75, 0.95, 0.3)) * 0.5 * b)
        return img

    def halo(self, x, y, r, col):
        H, W = self.H, self.W
        R = int(4 * r) + 2
        x0, x1, y0, y1 = max(int(x) - R, 0), min(int(x) + R, W), max(int(y) - R, 0), min(int(y) + R, H)
        out = np.zeros((H, W, 3), np.float32)
        if x1 <= x0 or y1 <= y0:
            return out
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d2 = ((xx - x) ** 2 + (yy - y) ** 2) / (r * r)
        out[y0:y1, x0:x1] = np.exp(-d2)[..., None] * col
        return out

    # -------------------------------------------------------------- 320-375 s: the bell (stand-in)
    def bell(self, t):
        H, W = self.H, self.W
        s = S.STRIKE
        img = np.zeros((H, W, 3), np.float32)
        img[:] = lin((0.03, 0.035, 0.06))
        zoom = 1.0 + 0.08 * float(S.smooth(s, 370.0, t))
        cx, cy = W / 2 + 0.02 * W * float(S.smooth(s, 370.0, t)), 0.40 * H
        # a window of night sky on the right, the lantern on the left
        cv2.rectangle(img, (int(0.80 * W), int(0.12 * H)), (int(0.90 * W), int(0.42 * H)), tuple(float(c) for c in lin((0.06, 0.09, 0.2))), -1)
        lx, ly = 0.20 * W, 0.30 * H
        fl = 0.9 + 0.1 * math.sin(t * 6.1) * math.sin(t * 2.3)
        img += self.halo(lx, ly, 0.22 * H, lin((1.0, 0.55, 0.2)) * 0.16 * fl)
        cv2.circle(img, (int(lx), int(ly)), int(0.012 * H), tuple(float(c) for c in lin((1.0, 0.75, 0.4)) * fl), -1, cv2.LINE_AA)
        # the bell: a tuned bell's profile, swinging a little after the strike
        swing = 1.4 * math.sin(2 * math.pi * 0.45 * max(t - s, 0)) * math.exp(-max(t - s, 0) / 9) if t >= s else 0.0
        hgt = 0.48 * H * zoom
        ys = np.linspace(0, 1, 200)
        shoulder = np.sqrt(np.clip(ys / 0.10, 0, 1))                    # the rounded shoulder under the crown
        half = (0.17 * shoulder + 0.08 * ys ** 1.6 + 0.30 * np.clip((ys - 0.70) / 0.30, 0, 1) ** 2.0) * hgt
        half[0] = 0.0
        outline = np.concatenate([np.stack([-half, ys * hgt], 1), np.stack([half[::-1], ys[::-1] * hgt], 1)])
        a = math.radians(swing)
        R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        pts = outline @ R.T + np.array([cx, cy - 0.5 * hgt])
        mask = np.zeros((H, W), np.uint8)
        cv2.fillPoly(mask, [np.round(pts * 8).astype(np.int32)], 255, cv2.LINE_AA, shift=3)
        m = mask.astype(np.float32) / 255
        xx = (np.arange(W, dtype=np.float32)[None, :] - cx) / (0.3 * hgt)
        lam = np.clip(0.55 - 0.45 * xx, 0.05, 1.0)                       # lit from the lantern on the left
        spec = np.exp(-((xx + 0.45) / 0.08) ** 2) * 2.5                   # a bright streak of reflected lantern light
        bronze = lin((0.62, 0.40, 0.16))[None, None, :] * lam[..., None] * 0.55 + lin((1.0, 0.8, 0.5)) * spec[..., None] * 0.6
        img = img * (1 - m[..., None]) + np.broadcast_to(bronze, (H, W, 3)) * m[..., None]
        # the basin below: the hum drawn on the water as standing waves (Faraday waves, at half the hum)
        bx, by, bw, bh = W / 2, 0.86 * H, 0.22 * W, 0.045 * H
        yy, xx2 = np.mgrid[0:H, 0:W].astype(np.float32)
        e = ((xx2 - bx) / bw) ** 2 + ((yy - by) / bh) ** 2
        basin = (e <= 1).astype(np.float32)
        amp = math.exp(-max(t - s, 0) / 38.0) if t >= s else 0.0
        wave = np.cos((xx2 - bx) / (0.012 * W)) * np.cos((yy - by) / (0.004 * W)) * math.cos(2 * math.pi * 0.5 * t)
        water = lin((0.04, 0.05, 0.09)) + lin((1.0, 0.7, 0.35))[None, None, :] * (0.15 * amp * np.clip(wave, 0, 1))[..., None]
        img = img * (1 - basin[..., None]) + water * basin[..., None]
        # dust shaken off the lip, falling slowly through the lantern light
        if t > s:
            rng = np.random.default_rng(29)
            n = 500
            x0 = cx + rng.uniform(-1, 1, n) * 0.46 * hgt
            y0 = cy + 0.5 * hgt + rng.uniform(-0.02, 0.02, n) * H
            tau = t - s - rng.uniform(0, 1.5, n)
            okk = tau > 0
            x = x0 + 0.01 * W * np.sin(tau * 0.7 + rng.uniform(0, 6, n))
            y = y0 + tau * 0.012 * H * rng.uniform(0.5, 1.5, n)
            b = np.exp(-np.clip(tau, 0, None) / 12.0) * okk * (y < H)
            for xi, yi, bi in zip(x[b > 0.02], y[b > 0.02], b[b > 0.02]):
                cv2.circle(img, (int(xi * 8), int(yi * 8)), 6, tuple(float(c) for c in lin((1.0, 0.85, 0.6)) * float(bi) * 0.8), -1, cv2.LINE_AA, shift=3)
        return img

    # -------------------------------------------------------------- 375-396 s: rings; 396-406.6 s: the title (stand-in)
    def rings(self, t):
        H, W = self.H, self.W
        img = np.zeros((H, W, 3), np.float32)
        img[:] = lin((0.012, 0.012, 0.03))
        a, c = S.DRAW_IN
        shrink = 1 - float(S.smooth(a, c, t))
        rng = np.random.default_rng(37)
        for k, (tr, motif) in enumerate(zip(S.RINGS, S.RING_MOTIFS)):
            if t < tr:
                continue
            r = min(t, S.FINAL) - tr
            rad = (0.04 + 0.075 * r) * H * shrink
            fade = 1.0 if t < a else shrink
            col = {"pluck": (1.0, 0.93, 0.82), "sand": (0.93, 0.9, 0.84), "wings": (0.55, 0.5, 0.75)}.get(motif)
            if motif == "ink":
                col = S.INKS[k % len(S.INKS)][1]
            if motif == "all":
                col = (1.0, 1.0, 1.0)
            if motif == "sand":
                ang = rng.uniform(0, 2 * math.pi, 1500)
                rr = rad + rng.normal(0, 0.004 * H, 1500)
                for x, y in zip(W / 2 + rr * np.cos(ang), H / 2 + rr * np.sin(ang)):
                    if 0 <= x < W and 0 <= y < H:
                        img[int(y), int(x)] += lin(col) * 0.5 * fade
            elif motif == "wings":
                ang = rng.uniform(0, 2 * math.pi, 600)
                for x, y in zip(W / 2 + rad * np.cos(ang), H / 2 + rad * np.sin(ang)):
                    cv2.circle(img, (int(x * 8), int(y * 8)), 10, tuple(float(cc) for cc in lin(col) * 0.6 * fade), -1, cv2.LINE_AA, shift=3)
            else:
                cv2.circle(img, (int(W / 2 * 8), int(H / 2 * 8)), int(rad * 8), tuple(float(cc) for cc in lin(col) * 0.9 * fade),
                           2 if motif == "ink" else 1, cv2.LINE_AA, shift=3)
        if t > a:                                           # the point they draw into
            img += self.halo(W / 2, H / 2, 0.004 * H, lin((1.0, 0.95, 0.9)) * float(S.smooth(a + 3, c, t)))
        return img

    def title(self, t):
        H, W = self.H, self.W
        T = t - S.TITLE_OFFSET                              # film II's time
        img = np.zeros((H, W, 3), np.float32)
        cy = H / 2
        pt = float(S.smooth(98.4, 99.0, T)) * (1 - float(S.smooth(107.0, 107.7, T)))
        stretch = float(S.smooth(101.6, 103.0, T)) * (1 - float(S.smooth(107.0, 107.7, T)))
        if stretch > 0:
            half = stretch * 0.48 * W
            xs = np.arange(W, dtype=np.float32)
            k = np.clip(np.abs(xs - W / 2) / max(half, 1), 0, 1)
            col = np.stack([np.interp(k, [0, 0.4, 0.75, 1], c) for c in zip(lin((1.0, 0.95, 0.88)), lin((1.0, 0.55, 0.2)),
                                                                              lin((0.75, 0.15, 0.1)), lin((0.05, 0.1, 0.5)))], 1)
            line = np.zeros((H, W), np.float32)
            line[int(cy) - 1:int(cy) + 1] = (k < 1)
            line = cv2.GaussianBlur(line, (0, 0), 1.0) + 0.3 * cv2.GaussianBlur(line, (0, 0), 8.0)
            img += line[..., None] * col[None, :, :]
        img += self.halo(W / 2, cy, 0.006 * H, lin((1.0, 0.96, 0.9)) * pt)
        return img

    # -------------------------------------------------------------- text
    def text_layer(self, key, text, size, style, tracking, y, align="center"):
        if key not in self.cache:
            H, W = self.H, self.W
            font = ImageFont.truetype(FONT % style, int(size * H / 1080))
            im = Image.new("L", (W, int(size * 2.2 * H / 1080)), 0)
            d = ImageDraw.Draw(im)
            widths = [d.textlength(ch, font=font) for ch in text]
            total = sum(widths) + tracking * H / 1080 * (len(text) - 1)
            x = (W - total) / 2 if align == "center" else 0.06 * W
            for ch, w in zip(text, widths):
                d.text((x, 0), ch, fill=255, font=font)
                x += w + tracking * H / 1080
            self.cache[key] = (np.asarray(im, np.float32) / 255, int(y * H))
        return self.cache[key]

    def overlay(self, img, t):
        H, W = self.H, self.W
        for a, c, text in S.LABELS:
            k = float(S.smooth(a, a + 0.8, t)) * (1 - float(S.smooth(c - 1.2, c, t)))
            if k > 0:
                m, y0 = self.text_layer("L" + text, text, 22, "Medium", 7, 0.935, align="left")
                img[y0:y0 + m.shape[0]] += m[..., None] * lin((0.8, 0.8, 0.82)) * 0.55 * k
        for a, c, cap, _, _ in S.CAPTIONS:
            if cap is None:
                continue
            k = float(S.smooth(a, a + 0.4, t)) * (1 - float(S.smooth(c - 0.2, c + 0.4, t)))
            if k > 0:
                m, y0 = self.text_layer("C" + cap, cap, 40, "Light", 1, 0.858)
                img[y0:y0 + m.shape[0]] = img[y0:y0 + m.shape[0]] * (1 - 0.5 * m[..., None] * k) + m[..., None] * lin((0.92, 0.92, 0.9)) * 0.8 * k
        T = t - S.TITLE_OFFSET
        for key, text, size, style, tr, y, a, col in [("W", "WAVEFRONT", 96, "ExtraLight", 38, 0.37, 102.8, (0.97, 0.95, 0.92)),
                                                    ("S", "A SOFTWARE DEFINED HOME THEATRE", 24, "Light", 9, 0.55, 104.4, (0.8, 0.8, 0.82)),
                                                    ("T", "Immerse your senses", 34, "LightItalic", 1, 0.61, 105.6, (1.0, 0.8, 0.6))]:
            k = float(S.smooth(a, a + 1.0, T)) * (1 - float(S.smooth(106.8, 107.5, T)))
            if k > 0:
                m, y0 = self.text_layer("T" + key, text, size, style, tr, y)
                rise = int((1 - k) * 0.02 * H) if key == "W" else 0
                img[y0 + rise:y0 + rise + m.shape[0]] += m[:H - y0 - rise][..., None] * lin(col) * k
        return img

    # -------------------------------------------------------------- one frame
    def render(self, t, dt):
        mv = S.MOVEMENTS
        if t < S.LINE_DRAW[0]:
            img = np.zeros((self.H, self.W, 3), np.float32)
        elif t < mv["line"][1]:
            img = self.strings(t)
        elif t < mv["shape"][1]:
            img = self.shape(t, dt)
            if t < S.STILL[1] + 1.0:                       # the strings' last frames, over the plate's arrival
                img = np.maximum(img, self.strings(min(t, S.STILL[1] - 1e-3)) * (1 - float(S.smooth(S.STILL[1], S.STILL[1] + 1.0, t))))
        elif t < mv["colour"][1]:
            img = self.colour(t)
            r0, r1 = S.RISE
            if t > r0:                                      # rising out of the water: the colours stretch into the sky's bands
                k = float(S.smooth(r0, r1, t))
                blur = cv2.blur(img, (max(1, int(k * self.W * 0.5)) | 1, max(1, int(k * 9)) | 1))
                img = blur * (1 - k) + self.flight(t) * k
        elif t < mv["flight"][1]:
            img = self.flight(t)
        elif t < mv["night"][1]:
            k = float(S.smooth(268.0, 276.0, t))
            img = self.flight(t) * (1 - k) + self.night(t) * k if k < 1 else self.night(t)
        elif t < mv["weight"][1]:
            k = float(S.smooth(321.0, 326.0, t))
            img = self.night(t) * (1 - k) + self.bell(t) * k if k < 1 else self.bell(t)
            if t > 366.0:
                img = img * (1 - float(S.smooth(366.0, 375.0, t))) + self.rings(t) * float(S.smooth(366.0, 375.0, t))
        elif t < mv["converge"][1]:
            img = self.rings(t)
        else:
            img = self.title(t)
        return self.overlay(img, t)


def to8(img, rng):
    x = enc(img) * 255 + rng.uniform(-0.5, 0.5, img.shape)   # dither: smooth gradients without banding
    return np.clip(np.round(x), 0, 255).astype(np.uint8)


def movement_start(t):
    for a, c in S.MOVEMENTS.values():
        if a <= t < c:
            return a
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?")
    ap.add_argument("--from", dest="t0", type=float, default=0.0)
    ap.add_argument("--to", dest="t1", type=float, default=S.DUR)
    ap.add_argument("--res", default="1920x1080")
    ap.add_argument("--ss", type=int, default=1)
    ap.add_argument("--stills")
    a = ap.parse_args()
    W, H = map(int, a.res.split("x"))
    fr = Frame(W * a.ss, H * a.ss)
    rng = np.random.default_rng(1)
    dt = 1 / S.FPS
    if a.stills:
        os.makedirs(os.path.join(HERE, "output", "stills"), exist_ok=True)
        want = sorted(float(x) for x in a.stills.split(","))
        t = movement_start(want[0]) if want[0] >= S.MOVEMENTS["shape"][0] else want[0]
        for w in want:
            if S.MOVEMENTS["shape"][0] <= w < S.MOVEMENTS["shape"][1]:
                t = max(t, S.MOVEMENTS["shape"][0])
                while t < w - 1e-6:                        # the sand needs its history
                    fr.shape(t, dt)
                    t += dt
            img = fr.render(w, dt)
            if a.ss > 1:
                img = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)
            path = os.path.join(HERE, "output", "stills", "t%06.1f.png" % w)
            cv2.imwrite(path, cv2.cvtColor(to8(img, rng), cv2.COLOR_RGB2BGR))
            print("wrote", path)
        return
    f0 = int(round(movement_start(a.t0) * S.FPS))
    f1 = int(round(a.t1 * S.FPS))
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(S.FPS),
                           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p",
                           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", a.out], stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        t = fi / S.FPS
        img = fr.render(t, dt)
        if a.ss > 1:
            img = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)
        ff.stdin.write(to8(img, rng).tobytes())
        if fi % (S.FPS * 10) == 0:
            print("%.0f s" % t, flush=True)
    ff.stdin.close()
    ff.wait()


if __name__ == "__main__":
    main()

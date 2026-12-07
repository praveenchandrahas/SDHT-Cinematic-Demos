"""The score of the showcase reel ("Resonance"): every time, place, pitch and level that sound and picture share.

Everything you see is drawn by a sound you hear, so this file is the single source: audio.py turns the events into
sound and picture.py draws them. The picture reads the events, never the rendered audio, so the mix can change later
(levels, a new sub) without a new render.

Times in seconds. Room coordinates in metres from the seat: x right, y towards the screen, z up (as in Spatial-Lab,
film I and film II). Screen coordinates: u from 0 (left) to 1 (right), v from 0 (top) to 1 (bottom).
The film is in A, and resolves to the D major of the Wavefront title (reused from film II).
"""
import json
import math
import os
import numpy as np

FPS = 24
FS = 48000
DUR = 410.0

# Speaker directions from the seat: the measured layout used by Spatial-Lab, film I and film II.
SPEAKERS = {
    "FL": (-0.437, 0.896, 0.085), "FR": (0.436, 0.894, 0.099),
    "TFL": (-0.345, 0.458, 0.819), "TFR": (0.374, 0.555, 0.743),
    "C": (0.0, 0.995, 0.103),
    "SL": (-0.812, -0.536, 0.230), "SR": (0.858, -0.472, 0.203),
}
VBAP_ORDER = ["FL", "FR", "TFL", "TFR", "C", "SL", "SR"]
FILE_ORDER = ["FL", "FR", "C", "LFE", "TFL", "TFR", "SL", "SR"]        # 7.1 order; the heights ride in BL/BR

# The screen as seen from the seat: about 55 degrees wide (film II's measurement), so +-27.5 degrees across and,
# at 16:9, +-16.3 degrees up and down, centred a little above ear height.
SCREEN_HALF_AZ = 27.5
SCREEN_HALF_EL = math.degrees(math.atan(math.tan(math.radians(SCREEN_HALF_AZ)) * 9 / 16))
SCREEN_EL0 = 5.0

# ------------------------------------------------------------------ the movements: (start, end)
MOVEMENTS = {
    "threshold": (0.0, 25.0),
    "line": (25.0, 75.0),
    "shape": (75.0, 135.0),
    "colour": (135.0, 205.0),
    "flight": (205.0, 270.0),
    "night": (270.0, 320.0),
    "weight": (320.0, 375.0),
    "converge": (375.0, 396.0),
    "title": (396.0, 406.6),
}
# Digital zero (nothing at all on any channel).
SILENCE = [(6.0, 10.0), (329.2, 332.0), (406.8, DUR)]

# On-screen labels: (in, out, text). Each fades as the hold begins.
LABELS = [(25.6, 35.0, "THE LINE"), (75.6, 85.0, "SHAPE"), (135.6, 145.0, "COLOUR"),
          (205.6, 215.0, "FLIGHT"), (270.6, 280.0, "NIGHT"), (320.6, 330.0, "WEIGHT")]

# Voice: (in, out, caption or None, spoken text, loudness in LUFS). Each line sounds from the centre speaker.
CAPTIONS = [
    (1.5, 3.6, "Settle in.", "Settle in.", -28.0),
    (4.0, 5.9, "Listen.", "Listen.", -28.0),
    (26.4, 30.0, "Every note, exactly where you see it.", "Every note... exactly where you see it.", -26.0),
    (30.6, 34.4, "Every line, as fine as light.", "Every line... as fine as light.", -26.0),
    (76.4, 79.0, "Sound has a shape.", "Sound has a shape.", -26.0),
    (79.8, 82.6, "Let it find you.", "Let it find you.", -26.0),
    (136.4, 139.6, "Now, let the colour in.", "Now... let the colour in.", -25.0),
    (140.4, 142.6, "All of it.", "All of it.", -25.0),
    (206.4, 208.4, "Look up.", "Look up.", -25.0),
    (209.0, 212.4, "Let them pass over you.", "Let them pass over you.", -25.0),
    (271.4, 273.4, "Lean in.", "Lean in.", -31.0),
    (274.0, 277.4, "The dark is full of things.", "The dark is full of things.", -31.0),
    (326.0, 328.6, "Hold still.", "Hold still.", -29.0),
    (400.5, 402.6, None, "Wavefront.", -24.0),
    (403.3, 405.6, None, "Immerse your senses.", -24.0),
]


def smooth(a, b, t):
    x = np.clip((np.asarray(t, float) - a) / (b - a), 0.0, 1.0)
    return x * x * (3 - 2 * x)


def polar(az_deg, el_deg, r=2.4):
    """Direction from the seat (azimuth right of straight ahead, elevation up) to room coordinates."""
    az, el = math.radians(az_deg), math.radians(el_deg)
    return np.array([r * math.sin(az) * math.cos(el), r * math.cos(az) * math.cos(el), r * math.sin(el)])


def screen_to_dir(u, v):
    """A point on the screen (u, v in 0..1) to (azimuth, elevation) from the seat."""
    az = (u - 0.5) * 2 * SCREEN_HALF_AZ
    el = SCREEN_EL0 + (0.5 - v) * 2 * SCREEN_HALF_EL
    return az, el


def screen_pos(u, v, r=2.4):
    return polar(*screen_to_dir(u, v), r)


# ------------------------------------------------------------------ 0-25 s: the threshold
LINE_DRAW = (10.0, 14.0)              # the one-pixel line draws across, left to right; a bowed A3 rides its tip

# ------------------------------------------------------------------ 25-75 s: I. the line (strings)
# Ten strings, low at the bottom. The first line is string 5 (A3), across the middle of the frame.
STRING_F = [55.0, 110.0, 130.81, 146.83, 164.81, 220.0, 261.63, 293.66, 329.63, 392.0]
STRING_V = [0.5 + (5 - k) * 0.058 for k in range(10)]
STRING_APPEAR = {5: 10.0}             # string 5 is the threshold's line
STILL = (70.0, 75.0)                  # the strings fall still, and become the plate's edge


def _plucks():
    rng = np.random.default_rng(31)
    out = [dict(t=25.0, s=5, u=0.5, a=1.0), dict(t=28.6, s=5, u=0.32, a=0.55), dict(t=32.4, s=5, u=0.68, a=0.55)]
    order = [4, 6, 3, 7, 2, 8, 1, 9, 0]
    for i, s in enumerate(order):                       # each new string arrives with its first pluck
        t = 35.0 + 1.6 * i
        STRING_APPEAR[s] = t
        out.append(dict(t=t, s=s, u=float(rng.uniform(0.25, 0.75)), a=0.75))
    # two hands play the same figure, one a little slower: the pattern drifts apart and back (49-69 s)
    figure = [5, 7, 9, 6, 8, 7]
    for hand, step, u0 in [(0, 0.50, 0.30), (1, 0.515, 0.70)]:
        t, k = 49.0, 0
        while t < 68.6:
            dens = float(smooth(49.0, 54.0, t) * (1 - smooth(65.0, 68.6, t)))
            if dens > 0.15:
                u = u0 + 0.14 * math.sin(0.45 * t + hand * 2.1)
                out.append(dict(t=round(t, 4), s=figure[k % len(figure)], u=u, a=0.35 + 0.4 * dens))
            t += step
            k += 1
    for t in [50.0, 54.0, 58.0, 62.0, 66.0]:            # the low string under it all, struck in the middle
        out.append(dict(t=t, s=0, u=0.5, a=0.9))
    out.append(dict(t=69.4, s=5, u=0.5, a=0.8))         # the last pluck, where the first one was
    return sorted(out, key=lambda e: e["t"])


PLUCKS = _plucks()

# ------------------------------------------------------------------ 75-135 s: II. shape (a plate, sand, Chladni figures)
# A free square plate seen from above. Each figure is a mode of the plate; its tone keeps the plate's frequency ratios
# (proportional to m^2 + n^2 for this simple model) and comes from a different speaker, working round the room.
POUR = (74.6, 76.2)
FIGURES = []
for i, ((m, n, sgn), spk) in enumerate(zip([(1, 2, 1), (1, 3, -1), (2, 3, 1), (1, 4, 1), (3, 4, -1), (2, 5, 1), (4, 5, -1)],
                                           ["C", "FR", "SR", "TFR", "TFL", "SL", "FL"])):
    FIGURES.append(dict(t=76.0 + 8.0 * i, m=m, n=n, sign=sgn, f=round(33.0 * (m * m + n * n), 2), spk=spk))
FIGURE_END = 132.0
WATER_IN = (131.5, 135.5)             # water floods the plate; the sand lifts into it as the first white lines

# ------------------------------------------------------------------ 135-205 s: III. colour (inks on water, marbling)
# One colour per note, one note per speaker: the chord builds round the room as the colour builds on the water.
# Colours are Rec.709 (display-referred, 0..1), chosen near the edge of the triangle.
INKS = [
    ("red", (0.86, 0.06, 0.10), "FL", 110.0),
    ("orange", (0.98, 0.45, 0.02), "C", 164.81),
    ("yellow", (0.98, 0.86, 0.08), "FR", 246.94),
    ("green", (0.06, 0.78, 0.30), "SR", 277.18),
    ("cyan", (0.02, 0.76, 0.88), "TFR", 329.63),
    ("blue", (0.12, 0.22, 0.95), "TFL", 415.30),
    ("magenta", (0.90, 0.10, 0.70), "SL", 493.88),
]
WATER_RGB = (0.035, 0.03, 0.11)       # dark indigo, not black
BATH_W = 16 / 9                       # the bath fills the frame: x in 0..16/9, y in 0..1


def _drops():
    rng = np.random.default_rng(47)
    out = [dict(t=135.6, ink=-1, x=0.62, y=0.48, r=0.10), dict(t=136.3, ink=-1, x=1.18, y=0.55, r=0.08)]   # white first
    for i in range(len(INKS)):
        t = 138.0 + 6.0 * i
        cx, cy = float(rng.uniform(0.3, BATH_W - 0.3)), float(rng.uniform(0.25, 0.75))
        out.append(dict(t=t, ink=i, x=cx, y=cy, r=float(rng.uniform(0.12, 0.16))))
        for k in range(4):                              # smaller drops follow, scattered over the bath
            out.append(dict(t=round(t + 1.2 + 1.1 * k, 3), ink=i, x=float(rng.uniform(0.1, BATH_W - 0.1)),
                            y=float(rng.uniform(0.1, 0.9)), r=float(rng.uniform(0.05, 0.085))))
    # then the colours return, one inside the next, at two places: rings
    for k, i in enumerate([0, 2, 4, 6, 1, 3, 5, 0, 2, 4, 6, 1]):
        out.append(dict(t=round(176.0 + 0.32 * k, 3), ink=i, x=0.62, y=0.5, r=0.05))
        out.append(dict(t=round(176.16 + 0.32 * k, 3), ink=(i + 3) % 7, x=1.16, y=0.5, r=0.05))
    return sorted(out, key=lambda e: e["t"])


DROPS = _drops()
DROP_GROW = 1.4                       # seconds for a drop to spread to its full size
# Comb strokes through the inks (ebru): start, length, direction (degrees), tine spacing, shift z, sharpness c, tine offset.
# A stroke straight back along the same tines would undo the first exactly; the return runs between them.
STROKES = [dict(t=180.5, d=4.0, ang=0.0, spacing=0.11, z=0.14, c=0.05),
           dict(t=185.5, d=4.0, ang=180.0, spacing=0.11, z=0.14, c=0.05, phase=0.055),   # back between the first tines
           dict(t=190.5, d=4.0, ang=90.0, spacing=0.055, z=0.07, c=0.025),
           dict(t=195.5, d=4.0, ang=0.0, spacing=0.22, z=0.10, c=0.08)]
RISE = (200.0, 205.0)                 # the camera rises out of the bath; the colours become the sky

# ------------------------------------------------------------------ 205-270 s: IV. flight (a murmuration at sunset)
# Where the flock is, as a direction from the seat: (time, azimuth, elevation, angular spread in degrees).
# Off screen means only heard: it enters from the left, passes overhead, swings round the right and comes back.
FLOCK_PATH = [(205.0, -70, 10, 8), (209.0, -28, 9, 10), (215.0, -4, 8, 16), (221.0, 12, 11, 20), (227.0, 4, 17, 15),
              (232.0, 0, 62, 26), (237.0, 38, 52, 20), (242.0, 92, 20, 14), (247.0, 58, 8, 16), (252.0, 18, 7, 24),
              (258.0, -8, 9, 30), (263.0, -18, 4, 12), (268.0, -21, 1, 3)]
SUN = dict(az=9.0, el=(3.2, -1.2), t=(205.0, 268.0))     # sinks onto the horizon and below it


def flock_at(t):
    ts = [p[0] for p in FLOCK_PATH]
    t = min(max(t, ts[0]), ts[-1])
    i = max(0, min(len(ts) - 2, int(np.searchsorted(ts, t, side="right") - 1)))
    p0, p1 = FLOCK_PATH[max(i - 1, 0)], FLOCK_PATH[i]
    p2, p3 = FLOCK_PATH[i + 1], FLOCK_PATH[min(i + 2, len(ts) - 1)]
    f = (t - p1[0]) / (p2[0] - p1[0])

    def cat(a, b, c, d):
        return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)
    return tuple(float(cat(p0[k], p1[k], p2[k], p3[k])) for k in (1, 2, 3))


def _calls():
    rng = np.random.default_rng(59)
    out, t = [], 207.0
    while t < 264.0:
        az, el, sp = flock_at(t)
        out.append(dict(t=round(t, 3), az=az + float(rng.normal(0, sp * 0.6)), el=max(0.0, el + float(rng.normal(0, sp * 0.4))),
                        f=float(rng.uniform(2600, 4200))))
        t += float(rng.uniform(0.35, 1.6))
    return out


CALLS = _calls()

# ------------------------------------------------------------------ 270-320 s: V. night
CRICKETS = [dict(az=-75, el=2, rate=1.05, f=4400), dict(az=-25, el=0, rate=0.85, f=4900), dict(az=55, el=3, rate=1.2, f=4150),
            dict(az=100, el=4, rate=0.95, f=4650), dict(az=-110, el=6, rate=0.75, f=5100)]
OWL = [(286.0, 34, 55), (300.5, 34, 55)]
STREAM = dict(az=0, el=-2)


def _fireflies():
    rng = np.random.default_rng(71)
    return [dict(t=round(float(rng.uniform(276, 316)), 3), u=float(rng.uniform(0.08, 0.92)), v=float(rng.uniform(0.52, 0.88)),
                 d=float(rng.uniform(1.2, 2.4))) for _ in range(26)]


FIREFLIES = _fireflies()
TOWER = dict(u=0.71, v=0.40)          # the lantern-lit tower on the hill

# ------------------------------------------------------------------ 320-375 s: VI. weight (the bell)
STRIKE = 332.0
# A tuned bell in A: hum, prime, tierce (minor third), quint, nominal, then the higher partials.
# The hum (55 Hz) sits in the room's clean band (47-57 Hz) and goes to the sub.
BELL_PARTIALS = [(55.0, 0.55, 38.0), (110.0, 1.0, 26.0), (131.6, 0.55, 16.0), (164.8, 0.35, 12.0), (220.0, 0.8, 10.0),
                 (329.0, 0.30, 6.0), (440.0, 0.25, 4.5), (545.0, 0.12, 3.0), (683.0, 0.08, 2.2), (880.0, 0.06, 1.6)]
WARBLE_HZ = 0.35                      # each partial is a close pair: the beat between them is the bell's warble

# ------------------------------------------------------------------ 375-396 s: convergence; 396-406.6 s: the title
RINGS = [375.5 + 1.5 * k for k in range(10)]           # rings spread from the basin; each brings back a motif
FINAL = 390.0                                           # one strike on all seven speakers at once
DRAW_IN = (390.4, 396.4)                                # the rings draw into a point, which opens the title
TITLE_FROM_FILM2 = 98.4                                 # film II's title (98.4-109 s there) is reused unchanged
TITLE_OFFSET = MOVEMENTS["title"][0] - TITLE_FROM_FILM2
RING_MOTIFS = ["pluck", "sand", "wings", "ink", "pluck", "sand", "wings", "ink", "pluck", "all"]


def events():
    """Everything above as one JSON-able dict (written to events.json for the picture and for review)."""
    return dict(fps=FPS, fs=FS, dur=DUR, movements=MOVEMENTS, silence=SILENCE, labels=LABELS,
                captions=[c[:3] for c in CAPTIONS], line_draw=LINE_DRAW,
                strings=dict(f=STRING_F, v=STRING_V, appear=STRING_APPEAR, still=STILL), plucks=PLUCKS,
                pour=POUR, figures=FIGURES, figure_end=FIGURE_END, water_in=WATER_IN,
                inks=INKS, drops=DROPS, strokes=STROKES, rise=RISE,
                flock_path=FLOCK_PATH, sun=SUN, calls=CALLS,
                crickets=CRICKETS, owl=OWL, fireflies=FIREFLIES, tower=TOWER,
                strike=STRIKE, bell_partials=BELL_PARTIALS, rings=RINGS, ring_motifs=RING_MOTIFS, final=FINAL,
                draw_in=DRAW_IN, title_offset=TITLE_OFFSET)


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "events.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(events(), f, indent=1)
    print("wrote", out, "-", len(PLUCKS), "plucks,", len(FIGURES), "figures,", len(DROPS), "drops,", len(CALLS), "calls")

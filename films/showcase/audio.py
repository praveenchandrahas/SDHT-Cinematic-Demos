"""The sound of the showcase reel: every event in score.py made audible and panned to the rig's 5.1.2 speakers.

usage: python3 audio.py output/mix.wav [voice folder, default output/vo; "" for no voice]
Writes a 24-bit 8-channel WAV in 7.1 file order (heights in BL/BR), and output/lfe-extension.wav: the bass below 45 Hz,
mixed but kept out of the film until the room has a sub that does not rattle there (the JBL A1500HI or a second sub).

Each movement is mixed on its own bus and set to a short-term loudness; then one gain for the whole film (true peak
-3 dBTP, no limiter). The room's rattles (film II's sweep, 2026-11-28) are respected: a notch at 63.6 Hz on everything,
the LFE high-passed at 45 Hz and peaking at -6 dBFS; the bass is written into the clean bands, 47-57 and 71-99 Hz.
"""
import importlib.util, math, os, sys, wave
import numpy as np
from scipy import signal
from scipy.io import wavfile
import score as S
from vbap import Vbap

HERE = os.path.dirname(os.path.abspath(__file__))
FS = S.FS
N = int(S.DUR * FS)
NAMES = S.VBAP_ORDER + ["LFE"]
IDX = {n: i for i, n in enumerate(NAMES)}
LFE = IDX["LFE"]
vb = Vbap(np.array([S.SPEAKERS[n] for n in S.VBAP_ORDER]))
RATTLE_HZ, SUB_FLOOR_HZ = 63.6, 45.0
EXT = np.zeros(N)                                   # the sub-45 Hz stem (not in the film)


# ------------------------------------------------------------------ helpers (after film II's sound/dsp.py)
def bus():
    return np.zeros((N, 8))


def tt(d):
    return np.arange(int(round(d * FS))) / FS


def env(n, a, r):
    e = np.ones(n)
    na, nr = min(int(a * FS), n), min(int(r * FS), n)
    if na:
        e[:na] *= np.sin(np.linspace(0, np.pi / 2, na)) ** 2
    if nr:
        e[n - nr:] *= np.sin(np.linspace(np.pi / 2, 0, nr)) ** 2
    return e


def filt(x, kind, f, order=4):
    return signal.sosfilt(signal.butter(order, f, kind, fs=FS, output="sos"), x, axis=0)


def noise(rng, d):
    return rng.standard_normal(int(round(d * FS)))


def pink(rng, d):
    b, a = [0.049922035, -0.095993537, 0.050612699, -0.004408786], [1, -2.494956002, 2.017265875, -0.522189400]
    return signal.lfilter(b, a, noise(rng, d)) * 8


def gains_at(p, spread=0.0):
    return vb.gains_spread(p, spread) if spread > 0.5 else vb.gains(p)


def put(b, mono, t0, p=None, names=None, gain=1.0, spread=0.0):
    """A sound at a fixed place: a direction (room coordinates) or named speakers."""
    i0 = int(round(t0 * FS))
    if i0 < 0:
        mono, i0 = mono[-i0:], 0
    n = min(len(mono), N - i0)
    if n <= 0:
        return
    if names is not None:
        for nm in names:
            b[i0:i0 + n, IDX[nm]] += gain * mono[:n]
        return
    g = gains_at(p, spread)
    b[i0:i0 + n, :7] += gain * mono[:n, None] * g[None, :]


def move(b, mono, t0, posfn, gain=1.0, spreadfn=None, block=512):
    """A sound that moves: posfn(film time) -> room coordinates; gains ramp across each block."""
    i0 = int(round(t0 * FS))
    n = min(len(mono), N - i0)
    edges = list(range(0, n, block)) + [n]

    def g_at(k):
        t = t0 + k / FS
        return gains_at(posfn(t), spreadfn(t) if spreadfn else 0.0)

    prev = g_at(0)
    for a, c in zip(edges[:-1], edges[1:]):
        cur = g_at(c)
        ramp = np.linspace(0, 1, c - a, endpoint=False)[:, None]
        b[i0 + a:i0 + c, :7] += gain * mono[a:c, None] * (prev * (1 - ramp) + cur * ramp)
        prev = cur


def pad(b, rng, t0, d, freqs, names, gain, a=2.0, r=2.0, lp=2500, bright=0.25):
    """A sustained chord, decorrelated per speaker (each gets its own detune and phase): enveloping, not a point."""
    t = tt(d)
    for nm in names:
        x = 0
        for f in freqs:
            for det in (-1, 1):
                fd = f * (1 + det * rng.uniform(0.001, 0.004))
                x = x + np.sin(2 * np.pi * fd * t + rng.uniform(0, 6.28)) + bright * np.sin(4 * np.pi * fd * t + rng.uniform(0, 6.28))
        put(b, filt(x / (2 * len(freqs)), "low", lp, 2) * env(len(t), a, r), t0, names=[nm], gain=gain)


def bellnote(f, d, decay=1.6, partials=((1, 1.0), (2.01, 0.35), (3.02, 0.16), (4.17, 0.08))):
    t = tt(d)
    x = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * decay * (1 + 0.9 * k)) for k, (m, a) in enumerate(partials))
    return x * env(len(t), 0.004, 0.2)


def thump(f_hi, f_lo, d, sweep, decay):
    t = tt(d)
    f = f_lo + (f_hi - f_lo) * np.exp(-t * sweep)
    return np.sin(2 * np.pi * np.cumsum(f) / FS) * np.exp(-t * decay) * env(len(t), 0.002, 0.05)


def lfe(b, x, t0, gain=1.0):
    put(b, filt(x, "low", 110, 4), t0, names=["LFE"], gain=gain)


def ext(x, t0, gain=1.0):
    """Content below 45 Hz for the extension stem."""
    i0 = int(round(t0 * FS))
    n = min(len(x), N - i0)
    EXT[i0:i0 + n] += gain * x[:n]


# ------------------------------------------------------------------ the instruments
def string_pluck(f, u, d=None):
    """A string plucked at u (0..1 along it): its harmonics, with the amplitudes a pluck there gives them
    (sin(n pi u) / n^2), each decaying a little faster than the last. picture.py draws the same modes."""
    d = d or (4.5 if f > 100 else 7.0)
    t = tt(d)
    x = np.zeros(len(t))
    for n in range(1, 40):
        fn = f * n * (1 + 0.0004 * n * n)               # a little stiffness, as in a real string
        if fn > 9000:
            break
        a = math.sin(n * math.pi * u) / n ** 1.6
        x += a * np.sin(2 * np.pi * fn * t) * np.exp(-t * (0.7 + 0.35 * n) * (f / 220.0) ** 0.3)
    return x * env(len(t), 0.0015, 0.3)


def bowed(f, d, rng, bow=0.12):
    """A bowed tone: a few harmonics with a slow swell and a little bow noise around the fundamental."""
    t = tt(d)
    x = sum(a * np.sin(2 * np.pi * f * n * t + rng.uniform(0, 6.28)) for n, a in [(1, 1.0), (2, 0.45), (3, 0.25), (4, 0.12), (5, 0.06)])
    hiss = filt(noise(rng, d), "bandpass", [f * 0.8, min(f * 6, 9000)], 2)
    return x + bow * hiss


def plate_tone(f, d, rng):
    """A bowed metal plate: the mode's tone with two quiet inharmonic partials and bow noise."""
    t = tt(d)
    x = np.sin(2 * np.pi * f * t) + 0.18 * np.sin(2 * np.pi * f * 2.76 * t + 1.0) + 0.07 * np.sin(2 * np.pi * f * 5.4 * t + 2.0)
    x += 0.05 * filt(noise(rng, d), "bandpass", [f * 0.9, f * 1.1], 2)
    return x


def grains(rng, d, rate_fn, f_lo=2500, f_hi=11000):
    """Sand: many tiny ticks, at rate_fn(time) per second."""
    n = int(round(d * FS))
    x = np.zeros(n)
    t = 0.0
    tick = filt(noise(rng, 0.004), "bandpass", [f_lo, f_hi], 2) * np.exp(-np.arange(int(0.004 * FS)) / (0.0007 * FS))
    while t < d:
        r = max(rate_fn(t), 0.5)
        t += rng.exponential(1.0 / r)
        i = int(t * FS)
        if i + len(tick) < n:
            x[i:i + len(tick)] += tick * rng.uniform(0.2, 1.0)
    return x


def water_drop(rng, f0=None):
    """A drop landing on water: a small click and the rising chirp of the bubble it traps."""
    f0 = f0 or rng.uniform(900, 1500)
    t = tt(0.18)
    chirp = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 2.2 * t / 0.18)) / FS) * np.exp(-t * rng.uniform(25, 40))
    click = filt(noise(rng, 0.006), "highpass", 2000, 2) * np.exp(-np.arange(int(0.006 * FS)) / (0.001 * FS))
    chirp[:len(click)] += 0.5 * click
    return chirp


def wings(rng, d):
    """The roar of many wings: band-passed noise with a fast irregular flutter."""
    x = filt(pink(rng, d), "bandpass", [180, 6000], 2)
    flutter = 0.6 + 0.4 * filt(np.abs(noise(rng, d)), "low", 14, 2) / 0.35
    return x * flutter


def chirp_call(rng, f):
    t = tt(0.09)
    fm = f * (1 + 0.25 * np.sin(2 * np.pi * rng.uniform(25, 45) * t))
    return np.sin(2 * np.pi * np.cumsum(fm) / FS) * np.sin(np.pi * t / 0.09) ** 2


def cricket(rng, f, d, rate):
    """Chirps of four pulses each, `rate` chirps a second, with small irregularities."""
    n = int(round(d * FS))
    x = np.zeros(n)
    pulse = np.sin(2 * np.pi * f * tt(0.012)) * np.sin(np.pi * tt(0.012) / 0.012) ** 2
    t = rng.uniform(0, 1)
    while t < d:
        for k in range(4):
            i = int((t + 0.022 * k) * FS)
            if i + len(pulse) < n:
                x[i:i + len(pulse)] += pulse
        t += 1.0 / rate * rng.uniform(0.85, 1.25)
        if rng.random() < 0.12:
            t += rng.uniform(1.5, 4.0)                  # a pause now and then
    return x


# ------------------------------------------------------------------ the movements
def m_threshold():
    rng = np.random.default_rng(101)
    b = bus()
    tone = filt(pink(rng, 6.0), "bandpass", [80, 2500], 2) * env(int(6 * FS), 2.0, 0.6)
    for nm in ["FL", "FR", "SL", "SR"]:                  # room tone, barely there
        put(b, np.roll(tone, int(rng.uniform(0, 2) * FS)), 0.0, names=[nm], gain=0.004)
    t0, t1 = S.LINE_DRAW
    d = 25.6 - t0
    x = bowed(220.0, d, rng) * env(int(d * FS), 1.2, 1.8)
    v = S.STRING_V[5]
    def tip(t):
        """While the line draws, the note rides its tip; once it spans the screen, the note spreads along it."""
        if t < t1:
            return S.screen_pos((t - t0) / (t1 - t0), v)
        return S.screen_pos(1.0 - 0.5 * float(S.smooth(t1, t1 + 6, t)), v)
    move(b, x, t0, tip, 0.5, spreadfn=lambda t: 0.0 if t < t1 else 22.0 * float(S.smooth(t1, t1 + 6, t)))
    pad(b, rng, 14.0, 11.6, [55.0, 110.0], ["FL", "FR"], 0.12, 4.0, 2.0, 400)
    return b


def m_line():
    rng = np.random.default_rng(102)
    b = bus()
    for e in S.PLUCKS:
        f = S.STRING_F[e["s"]]
        x = string_pluck(f, 0.2 + 0.6 * abs(e["u"] - 0.5) + 0.05)   # where along the string: off-centre gives brighter tone
        # the sound comes from where the string is plucked on screen
        put(b, x, e["t"], p=S.screen_pos(e["u"], S.STRING_V[e["s"]]), gain=0.42 * e["a"] * (220.0 / max(f, 110.0)) ** 0.25)
        if f < 60:
            lfe(b, np.sin(2 * np.pi * 55.0 * tt(6.0)) * np.exp(-tt(6.0) * 0.6) * env(int(6 * FS), 0.004, 0.3), e["t"], 0.9 * e["a"])
    air = filt(pink(rng, 36.0), "bandpass", [2000, 8000], 2) * env(int(36 * FS), 6.0, 6.0)
    for nm in ["SL", "SR", "TFL", "TFR"]:
        put(b, np.roll(air, int(rng.uniform(0, 5) * FS)), 35.0, names=[nm], gain=0.006)
    return b


def m_shape():
    rng = np.random.default_rng(103)
    b = bus()
    a, c = S.POUR
    d = c - a + 1.5
    pour = grains(rng, d, lambda t: 2500 * float(S.smooth(0, 0.4, t)) * (1 - float(S.smooth(c - a - 0.3, c - a + 1.2, t))))
    put(b, pour, a, names=["C"], gain=0.6)
    for i, fg in enumerate(S.FIGURES):
        t_next = S.FIGURES[i + 1]["t"] if i + 1 < len(S.FIGURES) else S.FIGURE_END
        d = t_next - fg["t"] + 1.6
        x = plate_tone(fg["f"], d, rng) * env(int(d * FS), 0.9, 1.6) * (330.0 / max(fg["f"], 330.0)) ** 0.35
        put(b, x, fg["t"], names=[fg["spk"]], gain=0.30)
        # the sand: a rush as it jumps, thinning as it settles on the figure's still lines
        s = grains(rng, 4.5, lambda t: 1800 * math.exp(-t / 0.9) + 25)
        put(b, s, fg["t"] + 0.15, names=[fg["spk"]], gain=0.45)
    # the water flooding in at the end
    w0, w1 = S.WATER_IN
    d = w1 - w0 + 2
    flood = filt(pink(rng, d), "bandpass", [150, 3000], 2) * env(int(d * FS), 2.0, 1.5)
    for nm in ["FL", "FR", "C"]:
        put(b, np.roll(flood, int(rng.uniform(0, 1) * FS)), w0, names=[nm], gain=0.05)
    return b


def m_colour():
    rng = np.random.default_rng(104)
    b = bus()
    end = S.RISE[1] + 2.0
    for e in S.DROPS:
        # each drop falls from the ceiling speakers and lands where it appears on the water
        u, v = e["x"] / S.BATH_W, e["y"]
        land = S.screen_pos(u, v)
        put(b, water_drop(rng), e["t"], p=land, gain=0.35 * (e["r"] / 0.12) ** 0.5)
        fall = filt(noise(rng, 0.35), "bandpass", [3000, 9000], 2) * np.linspace(0, 1, int(0.35 * FS)) ** 2 * 0.25
        top = S.polar(-30 if u < 0.5 else 30, 60)

        def falling(t, land=land, top=top, t1=e["t"]):
            k = float(S.smooth(t1 - 0.35, t1, t))
            return top * (1 - k) + land * k
        move(b, fall, e["t"] - 0.35, falling, 0.2, block=256)
        if e["ink"] >= 0 and e["r"] > 0.1:
            name, _, spk, f = S.INKS[e["ink"]]
            d = end - e["t"]
            # the ink's note joins the chord, in its own speaker, and stays
            pad(b, rng, e["t"], d, [f, f * 2.0], [spk], 0.11, 1.5, 4.0, 4000, 0.3)
            put(b, bellnote(f * 2, 3.0, 1.1), e["t"] + 0.05, names=[spk], gain=0.12)
        elif e["ink"] >= 0 and e["t"] > 175:                # the rings in the middle: a soft bell each
            put(b, bellnote(S.INKS[e["ink"]][3] * 4, 2.2, 1.8), e["t"], p=S.screen_pos(0.5, 0.5), gain=0.08)
    lfe(b, np.sin(2 * np.pi * 55.0 * tt(end - 138.0)) * env(int((end - 138.0) * FS), 6.0, 5.0), 138.0, 0.25)
    for st in S.STROKES:                                    # each comb stroke sweeps across the room the way it moves
        d = st["d"]
        x = filt(pink(rng, d), "bandpass", [500, 7000], 2) * np.sin(np.pi * tt(d) / d) ** 2
        ang = st["ang"]

        def path(t, st=st, ang=ang):
            k = float(S.smooth(st["t"], st["t"] + st["d"], t))
            if ang in (0.0, 180.0):
                u = k if ang == 0.0 else 1 - k
                return S.screen_pos(u, 0.5)
            v = k if ang == 90.0 else 1 - k                 # down the screen: from the heights to the centre
            return S.polar(0, 55 * (1 - v) + 2 * v)
        move(b, x, st["t"], path, 0.10, spreadfn=lambda t: 25.0)
    # the rise: the chord opens and lifts towards the heights as the camera leaves the water
    r0, r1 = S.RISE
    pad(b, rng, r0 - 1.0, r1 - r0 + 4.0, [220.0, 277.18, 329.63, 440.0], ["TFL", "TFR"], 0.07, 2.5, 3.0, 5000)
    return b


def m_flight():
    rng = np.random.default_rng(105)
    b = bus()
    t0, t1 = S.FLOCK_PATH[0][0], S.FLOCK_PATH[-1][0]
    d = t1 - t0
    x = wings(rng, d)
    # loudness follows how much of the flock there is and how close it feels (bigger spread = nearer)
    tl = np.arange(len(x)) / FS + t0
    spread = np.interp(tl, [p[0] for p in S.FLOCK_PATH], [p[3] for p in S.FLOCK_PATH])
    level = (spread / 20.0) ** 0.8 * env(len(x), 3.0, 4.0)
    move(b, x * level, t0, lambda t: S.polar(*S.flock_at(t)[:2]), 0.25,
         spreadfn=lambda t: min(60.0, 1.4 * S.flock_at(t)[2]), block=1024)
    for e in S.CALLS:
        put(b, chirp_call(rng, e["f"]), e["t"], p=S.polar(e["az"], e["el"]), gain=0.05)
    # warm air at sunset: A major, low and wide
    pad(b, rng, 204.0, 66.0, [110.0, 138.59, 164.81, 220.0], ["FL", "FR", "SL", "SR"], 0.06, 5.0, 6.0, 1600)
    # the flock overhead is felt as well as heard: a low swell in the clean band
    lfe(b, filt(pink(rng, 12.0), "bandpass", [48, 56], 2) * np.sin(np.pi * tt(12.0) / 12.0) ** 2, 227.0, 1.2)
    return b


def m_night():
    rng = np.random.default_rng(106)
    b = bus()
    t0, t1 = 268.0, 331.0
    d = t1 - t0
    fade = env(int(d * FS), 6.0, 3.5)
    for c in S.CRICKETS:
        x = cricket(rng, c["f"], d, c["rate"]) * fade
        put(b, x, t0, p=S.polar(c["az"], c["el"], 3.5), gain=0.020)
    st = filt(pink(rng, d), "bandpass", [300, 4000], 2) * (0.7 + 0.3 * filt(np.abs(noise(rng, d)), "low", 3, 2) / 0.35)
    put(b, st * fade, t0, p=S.polar(S.STREAM["az"], S.STREAM["el"], 4.0), gain=0.010, spread=12)
    for t, az, el in S.OWL:
        for k, (dt, f) in enumerate([(0.0, 410.0), (0.55, 380.0), (0.85, 380.0)]):
            tl = tt(0.42)
            hoot = np.sin(2 * np.pi * f * tl) * np.sin(np.pi * tl / 0.42) ** 1.5 + 0.1 * filt(noise(rng, 0.42), "bandpass", [f * 0.9, f * 1.4], 2)
            put(b, hoot, t + dt, p=S.polar(az, el, 6.0), gain=0.045)
    wind = filt(pink(rng, d), "bandpass", [120, 900], 2) * env(int(d * FS), 8.0, 4.0)
    for nm in ["SL", "SR"]:
        put(b, np.roll(wind, int(rng.uniform(0, 9) * FS)), t0, names=[nm], gain=0.006)
    return b


def m_weight():
    rng = np.random.default_rng(107)
    b = bus()
    s = S.STRIKE
    d = 43.0
    t = tt(d)
    # the clapper: a hard, bright transient and a body thump, at the bell (on the screen, centre)
    hit = filt(noise(rng, 0.05), "bandpass", [300, 9000], 2) * np.exp(-tt(0.05) / 0.006)
    put(b, hit, s, p=S.screen_pos(0.5, 0.45), gain=0.22, spread=25)
    put(b, thump(240, 110, 0.5, 30, 9), s, p=S.screen_pos(0.5, 0.45), gain=0.3, spread=25)
    for k, (f, a, tau) in enumerate(S.BELL_PARTIALS):
        # each partial is a close pair; their beat is the warble, and it turns slowly round the room
        x = a * (np.sin(2 * np.pi * (f - S.WARBLE_HZ / 2) * t) + np.sin(2 * np.pi * (f + S.WARBLE_HZ / 2) * t + rng.uniform(0, 1))) / 2
        x *= np.exp(-t / tau) * env(len(t), 0.003, 1.5)
        if f < 60:
            lfe(b, x, s, 1.0)                               # the hum, in the sub
            ext(np.sin(2 * np.pi * 27.5 * t) * 0.6 * np.exp(-t / 30.0) * env(len(t), 0.01, 1.5), s)   # its undertone, kept out
            put(b, x, s, names=["C"], gain=0.25)
            continue
        if k <= 2:                                          # prime and tierce: wide, the body of the bell
            for nm in ["FL", "FR", "C"]:
                put(b, x * (1.0 if nm == "C" else 0.7), s, names=[nm], gain=0.32)
            continue
        ph = k * 51.0
        move(b, x, s, lambda tm, ph=ph: S.polar(((tm - s) * 14.0 + ph) % 360 - 180, 18 + 25 * math.sin(math.radians(ph))), 0.28,
             spreadfn=lambda tm: 20.0, block=2048)
    for nm in ["SL", "SR", "TFL", "TFR"]:                   # the tower answers
        tail = filt(noise(rng, 6.0), "bandpass", [200, 3000], 2) * np.exp(-tt(6.0) / 1.6) * env(int(6 * FS), 0.04, 1.0)
        put(b, tail, s + 0.03 + 0.011 * IDX[nm], names=[nm], gain=0.05)
    ext(thump(42, 24, 3.0, 4, 1.4), s, 0.8)
    return b


def m_converge():
    rng = np.random.default_rng(108)
    b = bus()
    t0 = S.MOVEMENTS["converge"][0]
    pad(b, rng, t0, S.FINAL - t0 + 0.4, [110.0, 164.81, 220.0, 246.94, 329.63], ["FL", "FR", "C", "SL", "SR", "TFL", "TFR"],
        0.05, 6.0, 0.15, 3200)
    for k, (tr, motif) in enumerate(zip(S.RINGS, S.RING_MOTIFS)):
        grow = 0.5 + 0.5 * k / len(S.RINGS)
        if motif in ("pluck", "all"):
            s = [5, 7, 9, 6][k % 4]
            u = 0.3 + 0.4 * rng.random()
            put(b, string_pluck(S.STRING_F[s], 0.3), tr, p=S.screen_pos(u, 0.5), gain=0.35 * grow)
        if motif in ("sand", "all"):
            for nm in ["SL", "SR"]:
                put(b, grains(rng, 1.4, lambda t: 1500 * math.exp(-t / 0.4) + 20), tr + 0.05, names=[nm], gain=0.35 * grow)
        if motif in ("wings", "all"):
            x = wings(rng, 1.8) * np.sin(np.pi * tt(1.8) / 1.8) ** 2
            move(b, x, tr, lambda t, tr=tr: S.polar(-60 + 120 * float(S.smooth(tr, tr + 1.8, t)), 55), 0.22 * grow,
                 spreadfn=lambda t: 30.0, block=512)
        if motif in ("ink", "all"):
            i = k % len(S.INKS)
            put(b, bellnote(S.INKS[i][3] * 2, 2.5, 1.4), tr, names=[S.INKS[i][2]], gain=0.14 * grow)
            put(b, water_drop(rng), tr, p=S.screen_pos(0.5, 0.5), gain=0.2 * grow)
    # the final strike: the same click in all seven speakers at the same instant, so if the delays are right it is one
    f = S.FINAL
    click = filt(noise(rng, 0.03), "bandpass", [400, 10000], 2) * np.exp(-tt(0.03) / 0.003)
    click = click / np.max(np.abs(click))
    for nm in S.VBAP_ORDER:
        put(b, click, f, names=[nm], gain=0.55)
        put(b, bellnote(220.0, 3.0, 1.2), f, names=[nm], gain=0.07)
    put(b, thump(99, 48, 2.4, 6, 1.4), f, names=["C"], gain=0.5)
    lfe(b, thump(99, 48, 2.4, 6, 1.4), f, 1.0)
    ext(thump(44, 26, 2.4, 4, 1.4), f, 0.8)
    # drawing in: air closing from all round to the centre, as the rings shrink to a point
    a, c = S.DRAW_IN
    d = c - a
    for az, el in [(-110, 10), (110, 10), (-40, 55), (40, 55)]:
        x = filt(pink(rng, d), "bandpass", [2500, 8000], 2) * env(int(d * FS), 1.0, 0.8) * np.linspace(1.0, 0.4, int(d * FS))
        move(b, x, a, lambda t, az=az, el=el: S.polar(az * (1 - float(S.smooth(a, c, t))), el * (1 - float(S.smooth(a, c, t)))), 0.05,
             block=1024)
    return b


def m_title():
    """Film II's title, unchanged: its own sound bus (film2/sound/mix.py s_title), moved to this film's time."""
    film2 = os.path.normpath(os.path.join(HERE, "..", "film2", "sound"))
    sys.path.insert(0, film2)
    spec = importlib.util.spec_from_file_location("film2_mix", os.path.join(film2, "mix.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    src = mod.s_title()
    sys.path.remove(film2)
    a = int(round(S.TITLE_FROM_FILM2 * FS))
    seg = src[a:a + int(round((S.MOVEMENTS["title"][1] - S.MOVEMENTS["title"][0]) * FS))]
    b = bus()
    i0 = int(round(S.MOVEMENTS["title"][0] * FS))
    b[i0:i0 + len(seg)] = seg
    return b


# ------------------------------------------------------------------ loudness (BS.1770) and output
KB1 = [1.53512485958697, -2.69169618940638, 1.19839281085285]; KA1 = [1.0, -1.69065929318241, 0.73248077421585]
KB2 = [1.0, -2.0, 1.0]; KA2 = [1.0, -1.99004745483398, 0.99007225036621]
WEIGHT = np.array([1, 1, 1, 1, 1, 1.41, 1.41, 0.0])       # side surrounds +1.5 dB; heights 1.0; LFE not counted


def k_power(x):
    k = signal.lfilter(KB2, KA2, signal.lfilter(KB1, KA1, x, axis=0), axis=0)
    return (k ** 2) @ WEIGHT


def short_term(x, step=0.1):
    p = k_power(x)
    w = int(3 * FS)
    c = np.concatenate([[0], np.cumsum(p)])
    idx = np.arange(w, len(p) + 1, int(step * FS))
    return idx / FS, -0.691 + 10 * np.log10((c[idx] - c[idx - w]) / w + 1e-20)


def short_term_max(x, t0, t1):
    return short_term(x[int(t0 * FS):int(t1 * FS)])[1].max()


def integrated(x):
    """BS.1770-4 integrated loudness (400 ms blocks, 75% overlap, absolute and relative gates)."""
    p = k_power(x)
    w, h = int(0.4 * FS), int(0.1 * FS)
    c = np.concatenate([[0], np.cumsum(p)])
    idx = np.arange(w, len(p) + 1, h)
    z = (c[idx] - c[idx - w]) / w
    l = -0.691 + 10 * np.log10(z + 1e-20)
    z = z[l > -70]
    rel = -0.691 + 10 * np.log10(np.mean(z)) - 10
    z = z[-0.691 + 10 * np.log10(z) > rel]
    return -0.691 + 10 * np.log10(np.mean(z))


def lra(x):
    """EBU R128 loudness range from 3 s short-term values (absolute -70, relative -20 gate, 10th-95th percentile)."""
    _, st = short_term(x, 0.1)
    st = st[st > -70]
    p = 10 ** ((st + 0.691) / 10)
    st = st[st > -0.691 + 10 * np.log10(np.mean(p)) - 20]
    return float(np.percentile(st, 95) - np.percentile(st, 10))


def true_peak_db(x):
    return 20 * np.log10(max(np.max(np.abs(signal.resample_poly(x[:, i], 4, 1))) for i in range(x.shape[1])) + 1e-20)


def line_loudness(x):
    k = signal.lfilter(KB2, KA2, signal.lfilter(KB1, KA1, x))
    return -0.691 + 10 * np.log10(np.mean(k ** 2) + 1e-20)


def write24(path, x):
    d = np.clip(np.round(x * 8388607), -8388608, 8388607).astype("<i4")
    raw = d.reshape(-1, 1).view(np.uint8)[:, :3].tobytes()
    with wave.open(path, "wb") as w:
        w.setnchannels(x.shape[1]); w.setsampwidth(3); w.setframerate(FS); w.writeframes(raw)


def voice_track(folder):
    """The spoken lines on the centre speaker, each at its loudness, and a gentle duck (-3 dB) of the rest under them."""
    v, duck = np.zeros(N), np.ones(N)
    now = np.arange(N) / FS
    for i, (t0, t1, _, _, lufs) in enumerate(S.CAPTIONS):
        sr, x = wavfile.read(os.path.join(folder, "%02d.wav" % i))
        x = x.astype(float) / (np.iinfo(x.dtype).max if x.dtype.kind == "i" else 1)
        x = filt(signal.resample_poly(x, FS, sr), "high", 70, 2)
        x *= 10 ** ((lufs - line_loudness(x)) / 20) * env(len(x), 0.01, 0.08)
        i0 = int((t0 + 0.1) * FS)
        assert len(x) / FS <= t1 - t0, "voice line %d is longer than its slot" % i
        v[i0:i0 + len(x)] += x
        end = t0 + 0.1 + len(x) / FS
        duck = np.minimum(duck, 1 - 0.29 * (S.smooth(t0 - 0.3, t0 + 0.1, now) - S.smooth(end, end + 0.6, now)))
    return v, duck


# (movement, window to measure, target short-term max in LUFS, LFE peak in dBFS or None)
PLAN = [(m_threshold, (10.0, 25.0), -36.0, -24.0), (m_line, (35.0, 70.0), -27.0, -12.0), (m_shape, (76.0, 132.0), -28.0, None),
        (m_colour, (150.0, 200.0), -23.0, -16.0), (m_flight, (215.0, 265.0), -21.0, -14.0), (m_night, (280.0, 318.0), -36.0, None),
        (m_weight, (332.0, 345.0), -12.0, -6.0), (m_converge, (380.0, 392.0), -20.0, -8.0), (m_title, (399.2, 404.6), -21.0, -9.0)]


def protect(x):
    b, a = signal.iirnotch(RATTLE_HZ, 2.5, FS)
    for i in range(x.shape[1]):                         # one channel at a time: filtfilt on all eight needs gigabytes
        x[:, i] = signal.filtfilt(b, a, x[:, i])
    return x


def build(voice):
    mix = np.zeros((N, 8))
    report = []
    for fn, (a, c), target, lfe_peak in PLAN:
        b = fn()
        l = b[:, LFE].copy(); b[:, LFE] = 0
        g = 10 ** ((target - short_term_max(b, a, c)) / 20)
        b *= g
        if lfe_peak is not None and np.max(np.abs(l)) > 0:
            b[:, LFE] = l * (10 ** (lfe_peak / 20) / np.max(np.abs(l)))
        mix += b
        report.append((fn.__name__, target, 20 * np.log10(g)))
    mix = protect(mix)
    mix[:, LFE] = filt(mix[:, LFE], "high", SUB_FLOOR_HZ, 4)
    mix[:, LFE] *= 10 ** (-6 / 20) / np.max(np.abs(mix[:, LFE]))      # the filters took some level: back to -6 dBFS peak
    if voice:
        v, duck = voice_track(voice)
        mix *= duck[:, None]
        mix[:, IDX["C"]] += v
    for a, c in S.SILENCE:
        n0, n1 = int(a * FS), int(c * FS)
        mix[max(n0 - int(0.05 * FS), 0):n0] *= np.linspace(1, 0, n0 - max(n0 - int(0.05 * FS), 0))[:, None]
        mix[n0:n1] = 0
    tp = true_peak_db(mix[:, :7])
    g = 10 ** ((-3.0 - tp) / 20)                        # one gain for the whole film (the LFE keeps its -6 dBFS peak)
    mix[:, :7] *= g
    ext_stem = filt(EXT, "low", SUB_FLOOR_HZ, 4)
    ext_stem *= 10 ** (-6 / 20) / max(np.max(np.abs(ext_stem)), 1e-9)
    return mix, ext_stem, report, 20 * np.log10(g)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "output", "mix.wav")
    voice = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "output", "vo")
    mix, ext_stem, report, g = build(voice)
    write24(out, mix[:, [IDX[n] for n in S.FILE_ORDER]])
    write24(os.path.join(os.path.dirname(out), "lfe-extension.wav"), ext_stem[:, None])
    for name, target, gain in report:
        print("%-12s target %6.1f LUFS  bus gain %+6.1f dB" % (name, target, gain))
    print("film gain %+.1f dB" % g)
    for name, (a, c) in S.MOVEMENTS.items():
        print("  %-10s %5.1f-%5.1f s  short-term max %6.1f LUFS" % (name, a, c, short_term_max(mix, a, c)))
    print("integrated %.1f LUFS, LRA %.1f LU, true peak %.2f dBTP, LFE peak %.1f dBFS" %
          (integrated(mix), lra(mix), true_peak_db(mix), 20 * np.log10(np.max(np.abs(mix[:, LFE])) + 1e-12)))
    for a, c in S.SILENCE:
        print("  silence %.1f-%.1f s: peak %.1e" % (a, c, np.max(np.abs(mix[int(a * FS):int(c * FS)]))))
    print("wrote", out)

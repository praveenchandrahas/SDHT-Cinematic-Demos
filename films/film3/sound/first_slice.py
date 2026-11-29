"""Generate a 15-second Film III audiovisual proof slice.

This is a quiet, synthetic design test, not a final mix or a room-calibration signal.
It writes 24-bit PCM WAV in the documented Film II file-channel order.
"""

import argparse
import json
from pathlib import Path
import wave

import numpy as np

from timeline import FILE_CHANNEL_ORDER, SAMPLE_RATE
from sound.spatial import VBAPPanner, load_profile, slerp_direction


ENGINE_ORDER = ("FL", "FR", "TFL", "TFR", "C", "SL", "SR", "LFE")
DURATION_S = 15.0
PROFILE = load_profile()
PANNER = VBAPPanner(PROFILE)
ENGINE_INDEX = {name: index for index, name in enumerate(ENGINE_ORDER)}
DIRECTION_INDEX = {name: index for index, name in enumerate(PANNER.names)}
SPEAKER_VECTORS = {
    entry["name"]: np.asarray(entry["direction"], dtype=np.float64)
    for entry in PROFILE["speakers"]
    if entry["direction"] is not None
}


def _range(start_s, count, total):
    start = int(round(start_s * SAMPLE_RATE))
    end = min(start + count, total)
    return start, end


def _add_spatial(bus, signal, start_s, gains):
    signal = np.asarray(signal, dtype=np.float64)
    start, end = _range(start_s, len(signal), len(bus))
    if end <= start:
        return
    segment = signal[: end - start]
    for speaker_index, name in enumerate(PANNER.names):
        bus[start:end, ENGINE_INDEX[name]] += segment * gains[speaker_index]


def _add_moving_spatial(bus, signal, start_s, start_direction, end_direction, segments=100):
    """Add a continuous source path using short overlapping-free VBAP blocks."""
    signal = np.asarray(signal, dtype=np.float64)
    for block in range(segments):
        left = round(block * len(signal) / segments)
        right = round((block + 1) * len(signal) / segments)
        if right <= left:
            continue
        u = (block + 0.5) / segments
        direction = slerp_direction(start_direction, end_direction, u)
        gains = PANNER.pan(direction)
        block_start = start_s + left / SAMPLE_RATE
        _add_spatial(bus, signal[left:right], block_start, gains)


def _resonant_pulse(duration_s=0.7, amplitude=0.07):
    count = int(round(duration_s * SAMPLE_RATE))
    t = np.arange(count, dtype=np.float64) / SAMPLE_RATE
    attack = 1.0 - np.exp(-t / 0.004)
    decay = np.exp(-t / 0.24)
    tone = (
        np.sin(2 * np.pi * 392.0 * t)
        + 0.62 * np.sin(2 * np.pi * 587.33 * t + 0.3)
        + 0.28 * np.sin(2 * np.pi * 880.0 * t + 0.7)
    )
    return amplitude * attack * decay * tone / 1.9


def _tone_sweep(duration_s, start_hz, end_hz, amplitude):
    count = int(round(duration_s * SAMPLE_RATE))
    t = np.arange(count, dtype=np.float64) / SAMPLE_RATE
    phase = 2.0 * np.pi * (
        start_hz * t + 0.5 * (end_hz - start_hz) * (t * t / duration_s)
    )
    envelope = np.sin(np.pi * np.clip(t / duration_s, 0.0, 1.0)) ** 1.4
    return amplitude * envelope * np.sin(phase)


def _slow_noise(duration_s, amplitude, seed):
    count = int(round(duration_s * SAMPLE_RATE))
    rng = np.random.default_rng(seed)
    control_count = max(2, int(duration_s * 700))
    control = rng.normal(0.0, 1.0, control_count)
    x_control = np.linspace(0.0, duration_s, control_count, endpoint=False)
    x_audio = np.arange(count, dtype=np.float64) / SAMPLE_RATE
    noise = np.interp(x_audio, x_control, control)
    noise -= np.mean(noise)
    peak = np.max(np.abs(noise)) or 1.0
    return amplitude * noise / peak


def build_audio():
    total = int(round(DURATION_S * SAMPLE_RATE))
    bus = np.zeros((total, len(ENGINE_ORDER)), dtype=np.float64)

    # I. One small event, stable in front-centre.
    pulse = _resonant_pulse(0.75, 0.075)
    _add_spatial(bus, pulse, 0.9, PANNER.pan(SPEAKER_VECTORS["C"]))

    # II. Returns: progressively quieter, with distinct front-height locations.
    _add_spatial(bus, pulse * 0.34, 1.62, PANNER.pan(SPEAKER_VECTORS["TFL"]))
    _add_spatial(bus, pulse * 0.23, 2.08, PANNER.pan(SPEAKER_VECTORS["TFR"]))
    _add_spatial(bus, pulse * 0.13, 2.56, PANNER.pan(SPEAKER_VECTORS["FL"]))

    # III. Close frequencies interfere, but remain two related spatial sources.
    interference_duration = 2.8
    count = int(interference_duration * SAMPLE_RATE)
    t = np.arange(count, dtype=np.float64) / SAMPLE_RATE
    fade = np.sin(np.pi * np.clip(t / interference_duration, 0.0, 1.0)) ** 1.3
    tone_a = 0.018 * fade * np.sin(2 * np.pi * 336.0 * t)
    tone_b = 0.018 * fade * np.sin(2 * np.pi * 342.0 * t + 0.2)
    _add_spatial(bus, tone_a, 3.2, PANNER.pan(SPEAKER_VECTORS["TFL"]))
    _add_spatial(bus, tone_b, 3.2, PANNER.pan(SPEAKER_VECTORS["TFR"]))

    # IV/V. A restrained environmental bed opens around the listener.
    wind = _slow_noise(7.8, 0.009, seed=31)
    _add_spatial(bus, wind, 6.3, PANNER.pan(SPEAKER_VECTORS["SL"]) * 0.55)
    _add_spatial(bus, wind * 0.8, 6.3, PANNER.pan(SPEAKER_VECTORS["SR"]) * 0.55)
    _add_spatial(bus, wind * 0.25, 7.0, PANNER.pan(SPEAKER_VECTORS["TFL"]))
    _add_spatial(bus, wind * 0.25, 7.0, PANNER.pan(SPEAKER_VECTORS["TFR"]))

    # VI. The signal crosses the world: slow, continuous motion across front-height.
    crossing = _tone_sweep(4.0, 285.0, 510.0, 0.043)
    crossing += 0.12 * _slow_noise(4.0, 0.012, seed=73) * (
        np.sin(np.pi * np.arange(len(crossing)) / max(1, len(crossing) - 1)) ** 2
    )
    _add_moving_spatial(
        bus,
        crossing,
        9.0,
        SPEAKER_VECTORS["TFL"],
        SPEAKER_VECTORS["TFR"],
        segments=160,
    )

    # The low-frequency response belongs to the separate LFE channel.
    # 52 Hz, finite envelope, and deliberately low digital level: no subsonic stunt.
    lfe_count = int(2.1 * SAMPLE_RATE)
    lfe_t = np.arange(lfe_count, dtype=np.float64) / SAMPLE_RATE
    lfe_env = np.sin(np.pi * np.clip(lfe_t / 2.1, 0.0, 1.0)) ** 2
    bus[int(11.6 * SAMPLE_RATE) : int(11.6 * SAMPLE_RATE) + lfe_count, ENGINE_INDEX["LFE"]] += (
        0.018 * lfe_env * np.sin(2 * np.pi * 52.0 * lfe_t)
    )

    # Final contraction: one related note resolves to the centre image.
    final_tone = _tone_sweep(0.95, 510.0, 392.0, 0.022)
    _add_spatial(bus, final_tone, 13.95, PANNER.pan(SPEAKER_VECTORS["C"]))

    # Convert once, and only once, from engine bus order to file order.
    file_indices = [ENGINE_INDEX[name] for name in FILE_CHANNEL_ORDER]
    file_audio = bus[:, file_indices]

    peak = float(np.max(np.abs(file_audio)))
    if peak > 0.2:
        raise RuntimeError(f"prototype peak {peak:.4f} exceeds the -14 dBFS safety ceiling")

    return file_audio


def write_pcm24(path, audio):
    """Write interleaved signed 24-bit little-endian PCM without third-party codecs."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(audio, -1.0, 1.0)
    quantised = np.rint(clipped * 8_388_607.0).astype(np.int32).reshape(-1)
    packed = np.empty((quantised.size, 3), dtype=np.uint8)
    packed[:, 0] = quantised & 0xFF
    packed[:, 1] = (quantised >> 8) & 0xFF
    packed[:, 2] = (quantised >> 16) & 0xFF
    with wave.open(str(path), "wb") as output:
        output.setnchannels(len(FILE_CHANNEL_ORDER))
        output.setsampwidth(3)
        output.setframerate(SAMPLE_RATE)
        output.writeframes(packed.tobytes())
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        default="output/first_slice_5.1.2.wav",
        help="output 8-channel PCM24 WAV path",
    )
    args = parser.parse_args()
    audio = build_audio()
    path = write_pcm24(args.out, audio)
    peaks = {
        name: round(float(np.max(np.abs(audio[:, i]))), 7)
        for i, name in enumerate(FILE_CHANNEL_ORDER)
    }
    manifest = {
        "programme": "Film III — First vertical slice",
        "status": "technical_proof_not_final_mix",
        "duration_seconds": DURATION_S,
        "sample_rate_hz": SAMPLE_RATE,
        "sample_count_per_channel": len(audio),
        "channels": list(FILE_CHANNEL_ORDER),
        "room_profile_status": PROFILE["status"],
        "peak_linear_by_file_channel": peaks,
        "maximum_peak_linear": round(float(np.max(np.abs(audio))), 7),
        "notes": [
            "Spatial bus and file channel order are converted once at export.",
            "Room calibration, room EQ, delays, trims, and bass management are not baked in.",
            "The LFE event is a restrained 52 Hz finite envelope, not a subsonic effect.",
            "Physical channel routing still requires live identification through the actual playback chain."
        ],
    }
    Path(str(path) + ".json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {path} ({len(audio)} samples/channel, {audio.shape[1]} channels)")
    print(f"Peak: {manifest['maximum_peak_linear']:.5f} linear")
    for channel, peak in peaks.items():
        print(f"  {channel:>3}: {peak:.5f}")


if __name__ == "__main__":
    main()

"""Film III's shared picture/audio programme timeline.

Times are seconds. Programme interval is [0, DURATION_S): the end time is a
boundary, not a frame or audio sample. This module intentionally has no
third-party dependencies so timing can be tested on a clean Python install.
"""

FPS = 24
SAMPLE_RATE = 48_000
DURATION_S = 150.0
CHANNEL_COUNT = 8

# The final interleaved file order. Check this against the actual
# PipeWire/CamillaDSP/output-interface mapping before the first approved mix.
FILE_CHANNEL_ORDER = ("FL", "FR", "C", "LFE", "TFL", "TFR", "SL", "SR")

# Seven directional sources for VBAP; LFE is handled separately.
# The order is intentionally not the same as FILE_CHANNEL_ORDER.
VBAP_CHANNEL_ORDER = ("FL", "FR", "TFL", "TFR", "C", "SL", "SR")

# Each movement is [start, end), with adjacent movements meeting exactly.
SEQUENCES = (
    {"id": "stillness", "title": "Stillness", "start": 0.0, "end": 12.0},
    {"id": "return", "title": "Return", "start": 12.0, "end": 32.0},
    {"id": "interference", "title": "Interference", "start": 32.0, "end": 56.0},
    {"id": "persistence", "title": "Persistence", "start": 56.0, "end": 78.0},
    {"id": "world", "title": "The world", "start": 78.0, "end": 102.0},
    {"id": "signal", "title": "The signal crosses", "start": 102.0, "end": 126.0},
    {"id": "response", "title": "The world answers", "start": 126.0, "end": 144.0},
    {"id": "point", "title": "The point", "start": 144.0, "end": 150.0},
)

# Semantic anchors for the first animatic. These are not yet sample-accurate
# mix events; later event definitions should refer to these IDs.
MARKERS = (
    ("first_impulse", 5.0),
    ("first_returns", 14.0),
    ("interference", 32.0),
    ("persistence", 56.0),
    ("landscape_reveal", 78.0),
    ("signal_begins", 102.0),
    ("world_response", 126.0),
    ("contraction", 137.0),
    ("title", 146.0),
)


def frame_at(seconds):
    """Return the rounded programme-frame boundary for a time in seconds."""
    _check_time(seconds)
    return round(seconds * FPS)


def sample_at(seconds):
    """Return the rounded audio-sample boundary for a time in seconds."""
    _check_time(seconds)
    return round(seconds * SAMPLE_RATE)


def _check_time(seconds):
    if not isinstance(seconds, (int, float)):
        raise TypeError("time must be numeric")
    if not 0.0 <= seconds <= DURATION_S:
        raise ValueError("time must be within the programme, including its end boundary")


def validate_timeline():
    """Return a list of human-readable consistency errors; empty means valid."""
    errors = []

    if round(DURATION_S * FPS) != DURATION_S * FPS:
        errors.append("duration does not resolve to an integer number of video frames")

    expected_channels = ("FL", "FR", "C", "LFE", "TFL", "TFR", "SL", "SR")
    if FILE_CHANNEL_ORDER != expected_channels:
        errors.append("file channel order differs from the documented reference order")
    if len(FILE_CHANNEL_ORDER) != CHANNEL_COUNT or len(set(FILE_CHANNEL_ORDER)) != CHANNEL_COUNT:
        errors.append("file channel order has the wrong number of unique channels")
    if len(VBAP_CHANNEL_ORDER) != 7 or "LFE" in VBAP_CHANNEL_ORDER:
        errors.append("VBAP order must contain seven directional channels and no LFE")

    if not SEQUENCES:
        errors.append("programme has no sequences")
    else:
        if SEQUENCES[0]["start"] != 0.0:
            errors.append("first sequence does not start at zero")
        if SEQUENCES[-1]["end"] != DURATION_S:
            errors.append("last sequence does not end at programme duration")

        seen = set()
        previous_end = 0.0
        for sequence in SEQUENCES:
            sid = sequence["id"]
            if sid in seen:
                errors.append("duplicate sequence id: " + sid)
            seen.add(sid)
            if sequence["end"] <= sequence["start"]:
                errors.append("sequence has non-positive duration: " + sid)
            if abs(sequence["start"] - previous_end) > 1e-9:
                errors.append("gap or overlap before sequence: " + sid)
            previous_end = sequence["end"]

    marker_ids = set()
    for marker_id, seconds in MARKERS:
        if marker_id in marker_ids:
            errors.append("duplicate marker id: " + marker_id)
        marker_ids.add(marker_id)
        if not 0.0 <= seconds < DURATION_S:
            errors.append("marker outside programme: " + marker_id)

    return errors


if __name__ == "__main__":
    problems = validate_timeline()
    if problems:
        raise SystemExit("\n".join(problems))
    print(
        "Film III timeline OK: "
        + str(round(DURATION_S * FPS))
        + " frames, "
        + str(round(DURATION_S * SAMPLE_RATE))
        + " audio samples"
    )

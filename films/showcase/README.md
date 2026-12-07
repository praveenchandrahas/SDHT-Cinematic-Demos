# Showcase reel: Wavefront — Resonance (working title)

A 6:50 showcase of everything the rig does well, made to be watched rather than checked, though every scene is also a
test. It is not a numbered film: Films II and III tell stories without narration, while this reel has labels,
captions and a voice-over (the author's choice, 2026-12-07). The design, decisions and honesty rules are in the SDHT
project notes (`film3/plan.md`, "Resonance").

**The idea:** every picture is drawn by a sound you can hear. A string vibrates where its note comes from. Sand
settles into the shape of a tone from one speaker. Each ink falls with its own note from its own speaker. The flock's
wings cross the room as the birds cross the sky. The bell's hum ripples the water beneath it. Because picture and sound
come from the same events, any sync error would show.

| Time | Movement | Shows |
|---|---|---|
| 0:00-0:25 | Threshold: silence, then a one-pixel line | silence; a 1 px line; sound locked to the screen |
| 0:25-1:15 | The Line: a harp of hairline strings | detail, front imaging, sync |
| 1:15-2:15 | Shape: sand forms Chladni figures, a tone per speaker | texture, transients, speaker matching |
| 2:15-3:25 | Colour: inks dropped and combed on water (ebru) | vivid Rec.709 colour, envelopment, height |
| 3:25-4:30 | Flight: a murmuration at sunset | panning, overhead, gradients, highlight roll-off |
| 4:30-5:20 | Night: moonlight, crickets, an owl | shadow detail, the quietest sound |
| 5:20-6:15 | Weight: a bronze bell struck once | dynamics, the 55 Hz hum in the sub |
| 6:15-6:50 | The rings return every motif; one strike on every speaker; film II's Wavefront title | time alignment |

## Files

| File | What it does |
|---|---|
| `score.py` | every time, place, pitch and level that sound and picture share; writes `output/events.json` |
| `voice.py` | the spoken lines (Kokoro-82M, `af_heart`; model via `get-voice-model.sh`) |
| `audio.py` | the 5.1.2 mix, panned with Spatial-Lab's VBAP (`vbap.py`, copied from film II); `output/lfe-extension.wav` holds the bass below 45 Hz, kept out of the film |
| `picture.py` | the picture from the events (`--stills 30,100` for single frames) |
| `build.sh` | everything, then `output/resonance-preview.mkv` (H.264 SDR + 8-channel FLAC, 7.1 order, heights in BL/BR) |
| `tests/` | checks on the score |

Needs Python 3 with the packages in `requirements.txt`, ffmpeg with libx264, and the Inter font
(`fonts-inter` on Ubuntu). The title's sound is film II's own (`../film2/sound/mix.py`, `s_title`), moved in time.

```bash
cd films/showcase
pip install -r requirements.txt
./get-voice-model.sh      # once: about 355 MB, checked against voice-model.sha256
./build.sh                # about 15 minutes on two cores
```

## Status (2026-12-07): preview cut (M1)

Sound, voice and a full-length picture. Not yet listened to or watched on the rig.

- **Final in design:** the sound; the Threshold, Line, Shape and Colour pictures and the rings (2D, numpy and OpenCV).
- **Stand-ins:** Flight, Night and Weight are flat 2D sketches with the final timing, framing and events, so the
  sound can be judged against them; they are to be built as Blender scenes (M3). The title is a 2D sketch of film II's
  title, which the final cut reuses unchanged from film II's rendered frames.
- **Preview only:** SDR, 8-bit, 1080p, drawn at 1x. The final masters are HDR10 and SDR, 10-bit, with the 2D
  movements drawn at 2x and scaled down once (`--ss 2`).

Measured on `output/mix.wav`: integrated -23.5 LUFS, loudness range 20.2 LU (planned about 15: the night and the
opening are very quiet; check them against the projector and laptop fans), true peak -3.0 dBTP, LFE peak -6.0 dBFS with
its energy in the room's clean band (47-57 Hz) and a notch at 63.6 Hz; digital zero at 6-10 s, 329.2-332 s and from
406.8 s.

## Honesty rules for the copy

Colour is "inside what this screen can show", never wider; highlights are "mapped to fit"; sound is "around you" and
"over you", never "behind you" or a "full sphere" (5.1.2 with front heights, seat against the back wall). No
imitation of THX or Dolby trailer sounds, and no Dolby lines or branding.

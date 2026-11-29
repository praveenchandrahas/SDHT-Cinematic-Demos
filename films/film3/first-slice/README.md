# First vertical slice — implementation notes

This 15-second proof compresses the film's central transformation into one technical look-development test. It is not a proposed final pace or edit.

## What it tests

1. A localised front-centre impulse and distinct returns.
2. Interference between related tones.
3. A visual contour that becomes a single mineral landscape.
4. A held wide composition while a signal crosses the environment.
5. A moving front-height audio image and a separate, finite 52 Hz LFE swell.
6. A single conversion from spatial bus order to file channel order.

## Build

From this directory:

    python3 -m pip install -r requirements.txt
    python3 -m unittest discover -s tests -v
    python3 -m sound.first_slice --out output/first_slice_5.1.2.wav
    python3 -m visual.first_slice --out output/first_slice_visual.mp4

The visual preview uses a small Pillow-based procedural renderer so the visual timing can be tested without Blender. It is deliberately a look-development animatic, not the final rendering approach. The audio generator uses NumPy only and writes 24-bit PCM.

## Important limitations

- The profile is marked reference-only. Do not treat the WAV as ready for playback until the live channel order is identified through the actual playback chain.
- The panner uses the source-derived direction vectors; it does not infer accurate distance from provisional room measurements.
- No CamillaDSP EQ, delay, trim, bass management, or loudness normalisation is baked into the audio.
- The 52 Hz LFE event is a quiet design probe, not a subwoofer stress test.
- The MP4 is silent. The 8-channel WAV is separate so the channel order cannot be hidden by an assumed player mapping.
- Passing tests verifies code logic, not perceptual quality in the room.

# First vertical slice — implementation notes

This 15-second proof compresses the film's central transformation into one technical look-development test. It is not a proposed final pace or edit.

## What it tests

1. A localised front-centre impulse and distinct returns.
2. Interference between related tones.
3. A single 3D height field that becomes a mineral landscape.
4. A held wide composition while a disturbance moves across and affects that same terrain.
5. A moving front-height audio image and a separate, finite 52 Hz LFE swell.
6. A single conversion from spatial bus order to file channel order.

## Build

From `films/film3/`:

    python3 -m pip install -r requirements.txt
    python3 -m unittest discover -s tests -v
    python3 -m sound.first_slice --out output/first_slice_5.1.2.wav
    python3 -m visual.cinematic_render --out output/first_slice_premium.mp4

The upgraded visual proof uses a CPU ray-cast procedural height field, world-space surface normals, directional shadow sampling, rough mineral shading, haze, sparse airborne particles, and a terrain-space pressure front. It is not a Blender production scene and does not yet produce scene-linear EXR or HDR masters.

The older `visual.first_slice` Pillow renderer remains available as a very low-cost schematic comparison.

## Important limitations

- The profile is marked reference-only. Do not treat the WAV as ready for playback until the live channel order is identified through the actual playback chain.
- The panner uses source-derived direction vectors; it does not infer accurate distance from provisional room measurements.
- No CamillaDSP EQ, delay, trim, bass management, or loudness normalisation is baked into the audio.
- The 52 Hz LFE event is a quiet design probe, not a subwoofer stress test.
- The MP4 is silent. The 8-channel WAV is separate so the channel order cannot be hidden by an assumed player mapping.
- This is a 15-second look-development render, not the 150-second film or a final mastering deliverable.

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
    blender --background --factory-startup --python blender/build_first_slice.py -- \\
      --out-dir output/blender_frames --width 1280 --height 720 --fps 24 --samples 24

The Blender-native proof uses a 361×381 terrain mesh, a procedural Principled BSDF basalt material, Geometry Nodes for the expanding radial wave and travelling pressure front, a moving dust cloud, scattered outcrops, layered area lighting, and a world-volume atmosphere. It saves an editable `.blend` and renders a 360-frame PNG sequence with Cycles CPU and OpenImageDenoise. It remains an SDR look-development scene and does not yet produce a scene-linear EXR or HDR master. The earlier ray-cast renderer remains available as a faster comparison.

The older `visual.first_slice` Pillow renderer remains available as a very low-cost schematic comparison.

## Important limitations

- The profile is marked reference-only. Do not treat the WAV as ready for playback until the live channel order is identified through the actual playback chain.
- The panner uses source-derived direction vectors; it does not infer accurate distance from provisional room measurements.
- No CamillaDSP EQ, delay, trim, bass management, or loudness normalisation is baked into the audio.
- The 52 Hz LFE event is a quiet design probe, not a subwoofer stress test.
- The MP4 is silent. The 8-channel WAV is separate so the channel order cannot be hidden by an assumed player mapping.
- This is a 15-second look-development render, not the 150-second film or a final mastering deliverable.

# Technical architecture

## Principles

Film III follows Film II's strongest engineering idea: one timeline controls every shared visual and audio time. It does not copy Film II wholesale. Film II is a feasibility prototype with useful infrastructure and lessons; it is not yet a proven reusable film framework.

Keep the first implementation small and testable. Extract shared code only when its interface is clear and a second film genuinely needs it.

## Current vertical-slice layout

    films/film3/
    ├── timeline.py
    ├── rig/
    │   └── reference-room-profile.json
    ├── sound/
    │   ├── spatial.py
    │   └── first_slice.py
    ├── visual/
    │   ├── cinematic_render.py
    │   └── first_slice.py
    ├── tests/
    │   ├── test_timeline.py
    │   ├── test_room_profile.py
    │   ├── test_spatial.py
    │   └── test_cinematic_render.py
    └── output/                 # generated; ignored by Git

The ray-cast renderer is a look-development implementation. It is intentionally isolated from the future Blender scene and mastering layers so the visual idea can be tested quickly. Do not turn it into a general render framework unless another film needs the same interface.

## Source of truth and clocks

- Timeline rate: 24 frames per second.
- Audio rate: 48,000 samples per second.
- Programme duration: 150 seconds in the current draft.
- Video programme length: 3,600 frames, representing the half-open interval [0, 150) seconds.
- Audio programme length: 7,200,000 samples at 48 kHz.

The 15-second vertical slice is a compressed proof with 360 frames and 720,000 audio samples per channel. It does not redefine the full-film timeline.

## Visual pipeline

The current 15-second visual proof is generated in `visual/cinematic_render.py`:

1. Build a deterministic multiscale height field representing a single mineral basin.
2. Ray-cast the camera against the surface and refine the first surface intersection.
3. Derive normals, curvature, roughness and mineral variation at each visible point.
4. Shade the surface with directional light, short shadow rays, ambient occlusion, restrained mineral highlights and atmospheric perspective.
5. Reveal the terrain from a radial disturbance around the opening point.
6. Move a pressure front through the same terrain coordinates, adding a restrained crest, lee-side shadow and airborne grit.
7. Contract the final image towards the originating point.
8. Encode H.264 with FFmpeg and emit a JSON render manifest.

The renderer is deterministic in its terrain and particle seeds. Its current output is display-referred SDR video, not a scene-linear EXR intermediate. The next production renderer may move to Blender, but only after the material/terrain transformation and crossing shot are accepted.

## Audio pipeline

1. A single event schedule uses the same programme clock as the visuals.
2. The renderer produces seven directional speaker buses in the documented VBAP order, with LFE handled as a separate channel.
3. Spatialisation, distance cues, direct sound, early reflections, diffuse tail, and LFE are explicit operations.
4. The eight buses are reordered into the file channel order exactly once, at export.
5. Write 48 kHz audio and validate channel order, sample count, true peak, short-term loudness, DC offset, clipping, and unintended silence.
6. Listen to isolated channel-identification and representative scene renders on the actual calibrated system.

The final audio master must not bake in room correction that CamillaDSP already applies during playback.

## Room profile

`rig/reference-room-profile.json` records the current source-derived 5.1.2 geometry, the distinct spatial-bus/file/interface orders, and the expected mapping. Its status is deliberately **reference only, not live-mix approved**.

The Spatial-Lab direction vectors are a useful basis for spatial design. The rough distances and parts of the room geometry are not reliable enough for physical propagation calculations. Roomtone's plan-view azimuth/elevation values are not a substitute for the 3D VBAP vectors.

Before the first approved mix, run channel identification through the actual playback path and create a dated `approved-room-profile.json` from the verified result. The expected map in the reference file must not be mistaken for a live test result.

## Reproducibility

Every production render should emit a manifest containing:

- repository commit and working-tree state;
- Blender, Python, FFmpeg, and relevant library versions;
- render engine, device, resolution, samples, denoiser, and colour settings;
- timeline revision and deterministic random seeds;
- asset identifiers, licences, and checksums;
- audio sample rate, channel order, mix revision, and mastering settings.

Avoid nondeterministic procedural seeds unless the seed is recorded. Never overwrite final outputs silently.

## Validation and CI

Automated tests cover pure logic: timeline continuity, frame/sample conversion, channel order, room-profile mappings, VBAP behaviour, and representative ray-cast renderer phases. CI also builds the separate multichannel audio proof and the 15-second visual encode.

A green CI run is not visual, acoustic, or perceptual approval. Actual channel identification, listening at the calibrated seat, and projector review remain mandatory.

## First vertical slice

The 15-second slice is now implemented with a terrain-space visual disturbance, an explicit 8-channel audio mix, and automated tests. Its highest remaining risk is perceptual: the travelling signal must read as propagation through one material world, not as a graphic overlay. The next review should compare the render on the real screen and audition the separate WAV only after the playback mapping has been checked.

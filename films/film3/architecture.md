# Technical architecture

## Principles

Film III follows Film II's strongest engineering idea: one timeline controls every shared visual and audio time. It does not copy Film II wholesale. Film II is a feasibility prototype with useful infrastructure and lessons; it is not yet a proven reusable film framework.

Keep the first implementation small and testable. Extract shared code only when its interface is clear and a second film genuinely needs it.

## Proposed layout

    films/film3/
    ├── README.md
    ├── concept.md
    ├── storyboard.md
    ├── production-design.md
    ├── architecture.md
    ├── production-plan.md
    ├── timeline.py
    ├── rig/
    │   ├── reference-room-profile.json
    │   └── approved-room-profile.json    # only after live identification and verification
    ├── blender/
    │   ├── common.py
    │   ├── render.py
    │   └── scenes/
    ├── sound/
    │   ├── dsp.py
    │   ├── mix.py
    │   └── assets/
    ├── tools/
    │   ├── assemble.py
    │   ├── hdr.py
    │   └── validate.py
    ├── assets/
    │   └── manifest.json
    ├── tests/
    │   ├── test_timeline.py
    │   ├── test_room_profile.py
│   └── test_spatial.py
    └── output/

This is a target layout, not a demand to create every directory immediately. Add modules when the first test requires them.

## Source of truth and clocks

- Timeline rate: 24 frames per second.
- Audio rate: 48,000 samples per second.
- Programme duration: 150 seconds in the current draft.
- Video programme length: 3,600 frames, representing the half-open interval [0, 150) seconds.
- Audio programme length: 7,200,000 samples at 48 kHz.

The current timeline module defines movement boundaries and semantic anchor markers. Once production begins, audio events and visual events should refer to these markers or explicit timeline times rather than keeping separate, manually maintained copies of the same timing.

Use integer frame/sample indices at render boundaries. Convert from seconds once, with a documented rounding rule. A time of exactly 150 seconds is the end boundary, not a valid programme frame or audio sample.

## Visual pipeline

1. A scene module builds deterministic geometry, materials, lights, camera, and animation.
2. The renderer takes an explicit frame range, resolution, engine, sample count, and output directory.
3. Frames are written to scene-linear EXR with a documented units scale.
4. Assembly maps film time to scene frames and resolves overlaps/transitions.
5. Mastering creates the required SDR and, if the actual playback path supports it, HDR10 outputs.
6. A report records missing frames, out-of-range luminance, flash checks, encode metadata, and source revision.

Begin with proxy frames and a short representative section. Render strategy must be informed by actual render timings on the available machine; do not design around an assumed discrete GPU.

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

Automated tests should first cover pure logic: timeline continuity, frame/sample conversion, channel order, room-profile mappings, event bounds, and deterministic manifests. CI can run these tests and lightweight syntax checks.

Do not make GitHub Actions render the full film. A single low-resolution frame or a short representative clip may be used as a smoke test after the local build is stable, but a green CI run is not visual, acoustic, or perceptual approval.

## First vertical slice

A compressed 15-second technical slice is implemented under `sound/` and `visual/`. It uses the reference room geometry, has a separate 8-channel PCM24 WAV generator, and a silent Pillow-based visual look-development render. Its timing is deliberately compressed and is not a proposed final edit.

The next iteration of this slice should be reviewed on the real screen and through the actual playback route. Passing software tests is not perceptual approval.

The slice is intended to prove these elements before making all scenes:

- one localised impulse;
- at least one distinct reflection;
- one transition from abstract pattern to physical material;
- one movement using the actual height pair;
- one controlled low-frequency event;
- one complete encode and playback test.

This slice is the architecture proof. If it is not convincing in the room, revise the mix, the visual idea, or both before scaling up.

# Production plan

## M0 — Pre-production (current)

**Deliverables:** concept, timed storyboard, technical brief, executable timeline, Film2 integration notes, source-derived reference room profile, and a compressed technical vertical slice.

**Exit criteria:**
- the film has a distinct identity from Film II;
- the timed outline covers the complete programme;
- the real room geometry and channel map are identified as required inputs;
- the first vertical slice is defined;
- known uncertainties are explicit rather than silently assumed.

## M1 — Room and toolchain verification

**Work:**
- inspect the current Roomtone and Spatial-Lab room profile;
- confirm channel mapping end to end with the actual playback chain;
- establish the current Blender, Python, FFmpeg, and audio-library versions;
- measure low-resolution render time on the available machine;
- decide how scene-linear frames map to the actual SDR projector path and whether an HDR10 deliverable is useful.

**Exit criteria:** versioned room profile, reproducible preview command, confirmed channel map, documented display target, and a measured render-cost baseline.

## M2 — Audio-first animatic

**Work:**
- build the first impulse, returns, interference, and travelling-signal events;
- render a rough eight-channel mix at 48 kHz;
- create a simple visual animatic with timing and scale, not final shading;
- audition the decisive travelling-signal passage at the calibrated seat.

**Exit criteria:** the core idea is understandable without narration; event positions and timing remain stable; the sound field is spacious without relying on constant loudness or false rear localisation.

## M3 — Visual proof and transition design

**Work:**
- build and render the Blender-native 3D terrain scene with the procedural basalt material;
- test the expanding radial Geometry Nodes deformation and the later travelling pressure front;
- establish the dust response, atmospheric lighting, camera grammar, and final contraction;
- review the editable `.blend`, representative frames, and encoded 15-second clip;
- test darkness, highlight handling, atmosphere, and material detail on the real screen.

**Exit criteria:** the opening does not read as a generic visualiser; the same terrain carries both disturbances; the pressure front reads as an environmental event rather than a graphic overlay; material and atmosphere hold up at normal viewing size.

## M4 — Production pipeline

**Work:**
- implement deterministic scene rendering and range resume;
- implement audio event rendering and channel export;
- assemble all frames and audio from the shared timeline;
- generate SDR and, if justified, HDR10 masters;
- produce a machine-readable validation report and render manifest.

**Exit criteria:** a short section builds from source to encoded file without manual timing edits; missing frames and channel-order mistakes fail validation; outputs can be reproduced from a clean checkout.

## M5 — Full production and room review

**Work:**
- render the full 3,600-frame programme;
- mix and master all eight channels;
- inspect the whole film at normal playback speed;
- conduct listening and projection reviews in the real room;
- revise pacing, levels, transitions, and picture grade based on those reviews.

**Exit criteria:** no missing frames, unintended clipping, channel swaps, flash-safety failures, unlicensed assets, or unresolved sync errors; the film is perceptually coherent on the reference system.

## M6 — Release

**Deliverables:** source, asset manifest, reproducible build instructions, validation report, SDR master, optional verified HDR10 master, audio master, and concise release notes.

Large output files should be distributed as release assets or external artefacts, not stored in Git history.

## Prioritisation

Do not begin by building a large shared framework or rendering all scenes. The highest-risk artistic/technical question is whether the travelling disturbance can be perceived as a coherent event in the actual 5.1.2 room while the picture holds a wide composition. Solve that first. Then prove the abstract-to-landscape transformation. Only then scale production.

## Review gates

At each gate, preserve a short review render and record:
- what changed from the previous version;
- what the review was testing;
- what was observed on the screen and in the room;
- which issues remain;
- whether the next stage is justified.

A successful script exit code is not a substitute for viewing and listening to the result.

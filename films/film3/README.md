# Film III — The World That Listens

**Working format:** 2:30, 24 fps, 16:9  
**Working premise:** a disturbance enters an unformed field; repeated returns produce interference, persistence, and eventually a world. A later disturbance crosses that world, which seems to respond. The film contracts back to its starting point.

The title is a poetic frame, not a claim that the world has literal awareness. Sound does not magically create the world; sound and image form a shared cinematic metaphor for propagation, interaction, persistence, and response.

## Documents

- Concept — premise, emotional arc, and creative rules.
- Storyboard — timed first pass, with image and sound treated together.
- Production design — visual grammar, spatial audio grammar, and reference-room constraints.
- Architecture — proposed implementation and pipeline.
- Production plan — gates, tests, and sequence of work.
- timeline.py — executable timing source of truth.
- tests — dependency-free timeline tests.

## Status

**Pre-production.** The 150-second timeline is a working draft. There is no animatic, final score, approved asset list, Blender scene, or render pipeline for Film III yet. The first meaningful production milestone is a low-resolution audiovisual proof, not a full-resolution render.

## Working constraints

- Reference output layout: 5.1.2, eight-channel file order, 48 kHz audio.
- The actual speaker directions must be loaded from or checked against the current measured room profile before authoring spatial trajectories. Film II's coordinates are a starting reference, not an unquestioned calibration authority.
- The two height channels are front-height channels. Do not write for a rear-height pair or claim 360-degree discrete coverage.
- Make and test both the SDR projector path and any HDR10 path end to end. An HDR10 file by itself does not establish that the projector displays HDR as mastered.

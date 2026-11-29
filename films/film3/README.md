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
- rig/reference-room-profile.json — source-derived, explicitly unapproved geometry and channel map.
- first-slice/README.md — vertical-slice scope and build instructions.
- Review: [../../docs/first-slice-review.md](../../docs/first-slice-review.md) — output verification, measured peaks, visual critique, and next iteration.
- sound/ — reference-profile-driven 3D VBAP and 15-second 8-channel PCM prototype.
- visual/ — procedural visual look-development preview.
- tests — dependency-free timeline, room-profile, and panner tests.

## Status

**Pre-production.** The 150-second timeline is a working draft. A compressed 15-second technical slice now builds from a clean checkout in CI, with passing tests and downloadable audio/video outputs. Its visual result is not approved and it is not a final edit. There is no full animatic, final score, approved asset list, final Blender scene set, or full-film render pipeline for Film III yet. See the first-slice review before extending the look. The first meaningful production milestone is a low-resolution audiovisual proof, not a full-resolution render.

## Working constraints

- Reference output layout: 5.1.2, eight-channel file order, 48 kHz audio.
- The source-derived speaker direction vectors are available for proxy work. They are not a substitute for live channel-identification through the actual playback route.
- The two height channels are front-height channels, physically connected through interface ports labelled RL/RR. Do not write for a rear-height pair or claim 360-degree discrete coverage.
- Several speaker distances and room dimensions remain provisional. Do not derive physically precise propagation from them.
- Make and test both the SDR projector path and any HDR10 path end to end. An HDR10 file by itself does not establish that the projector displays HDR as mastered.

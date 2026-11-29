# Film III — The World That Listens

**Working format:** 2:30, 24 fps, 16:9  
**Working premise:** a disturbance enters an unformed field; repeated returns produce interference, persistence, and eventually a world. A later disturbance crosses that world, which seems to respond. The film contracts back to its starting point.

The title is a poetic frame, not a claim that the world has literal awareness. Sound does not magically create the world; sound and image form a shared cinematic metaphor for propagation, interaction, persistence, and response.

## Documents and implementation

- `concept.md` — premise, emotional arc, and creative rules.
- `storyboard.md` — timed first pass, with image and sound treated together.
- `production-design.md` — visual grammar, spatial audio grammar, and reference-room constraints.
- `architecture.md` — proposed implementation and pipeline.
- `production-plan.md` — gates, tests, and sequence of work.
- `timeline.py` — executable timing source of truth.
- `rig/reference-room-profile.json` — source-derived, explicitly unapproved geometry and channel map.
- `sound/` — reference-profile-driven 3D VBAP and 15-second 8-channel PCM prototype.
- `blender/build_first_slice.py` — native editable Blender scene and Cycles CPU frame renderer.
- `blender/README.md` — Blender build instructions and scene notes.
- `visual/cinematic_render.py` — earlier CPU ray-cast height-field proof, retained as a comparison renderer.
- `visual/first_slice.py` — original low-cost schematic renderer, retained for comparison and tests.
- `tests/` — timeline, room-profile, panner, and ray-cast renderer tests.
- `first-slice/README.md` — vertical-slice scope and build instructions.

## Status

**Pre-production / look development.** The 150-second timeline is a working draft. A Blender-native Cycles CPU scene is now in source, with the first clean-checkout render being validated in CI. It is designed to produce a 15-second 1280×720, 24 fps frame sequence, an editable `.blend`, a separate 8-channel PCM24 audio proof, and a render manifest. This is not the final edit, a full 150-second production, an HDR master, or approval of the actual room playback mapping.

The Blender scene now has a continuous mesh-based mineral basin, a radial opening disturbance, a Geometry Nodes pressure front, physically based rough rock shading, atmospheric scattering, foreground outcrops, moving mineral dust, and a camera contraction. It still requires frame-by-frame review and real-screen critique before its look is approved.

## Working constraints

- Reference output layout: 5.1.2, eight-channel file order, 48 kHz audio.
- Source-derived speaker vectors are available for proxy work. They are not a substitute for live channel identification through the actual playback route.
- The two height channels are front-height channels, physically connected through interface ports labelled RL/RR. Do not write for a rear-height pair or claim 360-degree discrete coverage.
- Several speaker distances and room dimensions remain provisional. Do not derive physically precise propagation from them.
- Make and test both the SDR projector path and any HDR10 path end to end. An HDR10 file by itself does not establish that the projector displays HDR as mastered.

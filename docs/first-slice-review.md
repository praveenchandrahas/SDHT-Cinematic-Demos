# First vertical-slice review

Review date: 2026-11-29  
Programme: Film III — The World That Listens  
Slice duration: 15 seconds

This is a technical proof, not a film approval. Rendered artefacts are kept out of Git history and distributed as downloadable preview artefacts.

## Iteration 1 — schematic terrain (superseded)

The first implementation used a low-cost Pillow renderer. It established the story timing and the broad movement from point to interference to terrain to crossing signal, but the result read like a topographic diagram. The terrain lacked convincing volume and the crossing was too much like a moving graphic.

That look has been superseded by Iteration 2. The earlier renderer remains in the source as a low-cost reference.

## Iteration 2 — ray-cast mineral terrain

### Render inspected

- Visual output: H.264, 1280×720, 24 fps, 360 frames, 15.000 seconds.
- Audio companion: PCM signed 24-bit little-endian, 48 kHz, 8 channels, 15.000 seconds.
- Image and sound are separate deliverables; the MP4 is intentionally silent pending verified multichannel playback metadata.
- Visual implementation: deterministic CPU ray-cast against a multiscale 3D procedural height field.

The 3D height field creates one continuous mineral basin. The camera resolves the first terrain intersection for each pixel; surface normals and curvature drive directional lighting, shadowing, roughness variation and atmospheric separation. The opening radial event changes the lighting on the same terrain. The later disturbance crosses that terrain in world coordinates and adds a pressure crest, a lee-side shadow and restrained airborne grit. The final passage contracts towards the originating point.

### Assessment

This is materially stronger than the schematic version: the surface has perspective, relief, shadow, rough mineral response and depth separation. The event is attached to the landscape rather than being a floating ring graphic.

It remains a **look-development render**, not final film imagery. It is not yet a Blender production scene, scene-linear EXR source, calibrated SDR projector grade, HDR10 deliverable, or full 150-second edit. The current result also uses stylised rather than measured physical propagation; room distances are not sufficiently verified to justify physical travel-time claims.

### Audio status

The WAV uses file order:

`FL, FR, C, LFE, TFL, TFR, SL, SR`

Its peak levels remain the previously measured quiet proof levels; the maximum is around -23.9 dBFS and the LFE probe is a finite 52 Hz event around -34.9 dBFS. These are digital peaks, not acoustic SPL.

No CamillaDSP EQ, delay, trim, crossover, or bass-management processing is baked into the audio. The file channel sequence is documented, but the physical channel mapping remains unverified through the exact live player → PipeWire/CamillaDSP → interface → amplifier path. Do not approve it for playback until that identification is completed.

### Validation status

- [x] 1280×720, 24 fps, 360-frame video inspected with FFprobe.
- [x] Eight-channel, 48 kHz, 24-bit PCM companion inspected with FFprobe.
- [x] Ray-cast renderer tests pass locally at reduced resolution.
- [x] Terrain, representative story phases, crossing response, and final contraction exercised by tests.
- [ ] GitHub Actions rebuild of Iteration 2 completed successfully.
- [ ] Actual channel identification through the live playback path.
- [ ] Listening test at the calibrated seat.
- [ ] Visual review on the actual projector.
- [ ] Approval of the material transformation and crossing shot.

## Iteration 3 — Blender-native Cycles scene (CI validation pending)

The editable scene source now lives at `films/film3/blender/build_first_slice.py`. It replaces the ray-cast renderer as the preferred visual production path. Its scene contract includes a continuous quad terrain, a procedural Principled basalt material, Geometry Nodes time-driven deformation, travelling dust, foreground outcrops, volumetric world atmosphere, an animated lighting reveal, camera movement, Cycles CPU and OpenImageDenoise.

The GitHub Actions workflow now downloads Blender 5.2.5 LTS, renders the complete 360-frame sequence, encodes an H.264 preview, and uploads the `.blend` and separate audio proof. This build has been committed but its first full render has not yet been validated. Do not treat the presence of the source script as proof that the Blender API, render, or visual result is correct.

## Decision

**Visual direction: Blender implementation is now the production candidate; approve only after the CI render is inspected.**  
**Audio architecture: continue prototype work, not room approval.**  
**Film concept: retain provisionally; the decisive travelling-signal shot still needs audience/perceptual testing.**

The next stage should inspect the actual Cycles output, refine the terrain's material identity, test how the front reads at normal viewing distance, and audition the multichannel movement after the actual channel map is checked. Do not scale this straight into a full-film render yet.

# First vertical-slice review

Review date: 2026-11-29  
Programme: Film III — The World That Listens  
Slice duration: 15 seconds

This is a technical proof, not a film approval. The local review files are deliberately kept outside Git so that rendered artefacts do not inflate source history.

## Deliverables inspected

| Output | Verified properties | Purpose |
|---|---|---|
| Silent visual preview | H.264, 960×540, 24 fps, 15.000 s | Test the opening motif, transformation, landscape hold, crossing event, and contraction |
| Multichannel audio | PCM signed 24-bit little-endian, 48 kHz, 8 channels, 15.000 s | Test discrete impulse/returns, front-height motion, and independent LFE treatment |
| Audio manifest | JSON sidecar | Record sample count, file channel order, peak levels, and profile caveats |
| Contact sheet | Six representative frames | Rapid visual review; not a substitute for viewing the sequence at speed |

Local review files (not repository assets):

- `film3_first_slice_visual.mp4`
- `film3_first_slice_5_1_2.wav`
- `film3_first_slice_audio_manifest.json`
- `film3_first_slice_contact_sheet.png`

The first local review files were produced using a local implementation matching the prototype sequence. Since then, GitHub Actions run [#4](https://github.com/praveenchandrahas/SDHT-Cinematic-Demos/actions/runs/46281423169) rebuilt the committed generators from a clean checkout and completed successfully. Its downloadable artifact contains the source-generated WAV, manifest, and MP4. This establishes a reproducible source-to-preview build; it does not establish perceptual quality or live-room correctness.

## Audio measurements

The WAV has the file channel order:

`FL, FR, C, LFE, TFL, TFR, SL, SR`

Measured peak magnitudes from the generated file:

| Channel | Peak (linear) | Approx. peak |
|---|---:|---:|
| FL | 0.02009 | -33.9 dBFS |
| FR | 0.01364 | -37.3 dBFS |
| C | 0.06383 | -23.9 dBFS |
| LFE | 0.01800 | -34.9 dBFS |
| TFL | 0.02552 | -31.9 dBFS |
| TFR | 0.01808 | -34.9 dBFS |
| SL | 0.02513 | -32.0 dBFS |
| SR | 0.02595 | -31.7 dBFS |

These are digital sample peaks, not acoustic SPL. The LFE test signal is a finite 52 Hz event with a peak around -34.9 dBFS. It is not an infrasonic effect or a subwoofer stress test.

No room EQ, CamillaDSP delay, trim, crossover, or bass-management processing is baked into the audio. The WAV has the documented channel sequence, but the channel mapping still requires verification through the actual player, PipeWire, CamillaDSP (if active), interface, and amplifier. Do not approve it for room playback until that identification is complete.

## Spatial panner: what is and is not established

The panner uses the seven 3D direction vectors captured in `rig/reference-room-profile.json`; LFE is handled separately. A separate numerical check of the intended panning method sampled 186 points across six great-circle routes (including TFL→TFR, SL→SR, FL→FR, C→TFL, SL→FL, and TFL→C). The sampled gains remained non-negative, power-normalised, and within three active speakers; the reconstructed direction closely followed the requested direction.

That is a mathematical check of the panning approach, not an execution report for the repository's full test suite, not a live channel test, and not perceptual localisation evidence. A source can be routed to the mathematically intended bus while the real system sends that bus to the wrong physical speaker.

## Visual review — not approved

The preview demonstrates the sequence at a schematic level:

- a point and expanding contours;
- overlapping contours and interference;
- a transformation towards a mineral landscape;
- a held wide composition with a travelling disturbance;
- contraction towards the originating point.

However, the current visual result does **not** yet meet the creative brief.

1. **The landscape reads like a topographic diagram.** The repeated contour lines are too literal and the surfaces lack convincing volume, roughness, and material response.
2. **The abstract-to-world transition is still too close to a crossfade.** The central premise requires the same geometry to change identity, not one image to dissolve into another.
3. **The crossing event is too graphic.** A moving ring overlay tells the viewer that a wave is travelling, but does not yet show dust, surface, atmosphere, and light responding as a physically coherent event.
4. **The camera and lighting do not yet establish sufficient scale.** The horizon and foreground need stronger depth cues, occlusion, parallax, and a more deliberate tonal hierarchy.

This is useful because it identifies the next visual task. Do not spend time polishing this look with more lines, glows, or particles.

## Next visual iteration

Replace the diagrammatic terrain with a continuous 2.5D or 3D field:

1. Start from a radial wave/interference height field, not a rendered 2D ring overlay.
2. Transform its phase/height structure into layered mineral relief. Preserve the original curved geometry as ridges, seams, and basin contours.
3. Use a grazing key light, restrained atmospheric perspective, roughness variation, and broad-scale relief to reveal material without relying on luminous wire lines.
4. Make the travelling signal perturb the same terrain field and particulate layer, with local response following the front's passage.
5. Keep the camera wide and nearly static during the crossing. The event itself—not a camera move—should establish distance and travel.

A Blender proof is justified once this transformation works in a low-cost procedural raster test or a minimal scene.

## Validation status

- [x] Local video stream and duration inspected with FFprobe.
- [x] Local audio format, duration, sample rate, channel count, and bit depth inspected with FFprobe.
- [x] Per-channel digital peak levels inspected.
- [x] Reference profile and expected channel order documented.
- [x] Numerical panning-method check completed independently.
- [x] Repository's full unittest suite passed from a clean checkout: 20 tests.
- [x] GitHub Actions run #4 completed successfully, including audio generation, full visual render/encode, and artifact upload.
- [ ] Actual channel identification through the live playback path.
- [ ] Listening test at the calibrated seat.
- [ ] Visual review on the actual projector.
- [ ] Approval of the abstract-to-landscape transition.

## Decision

**Audio architecture: proceed with further prototype work, not room approval.**  
**Visual direction: revise before Blender production.**  
**Film concept: retain provisionally; the decisive travelling-signal shot has not yet been proven.**

The next milestone should be a better material/height-field transformation and a short listening review of the signal crossing, not a full-film render.


## CI run record

- Successful run: [Film III checks — run #4](https://github.com/praveenchandrahas/SDHT-Cinematic-Demos/actions/runs/46281423169)
- Tested commit: `bbcf2580b07f6dd0c83e05cacad08e67b0b5dae7`
- Result: 20/20 unit tests passed; the 15-second eight-channel PCM24 WAV and 15-second silent H.264 MP4 were generated; artifact upload succeeded.
- Artifact: `film3-first-slice-bbcf2580b07f6dd0c83e05cacad08e67b0b5dae7` (retention through 2026-12-06).
- Earlier failures were useful: run #1 revealed missing FFmpeg in the runner; run #3 exposed the off-screen particle sampling edge case. Both have been corrected in the successful source revision.

# Film II source review — integration notes for Film III

Reviewed against the current source in Software-Defined-Home-Theatre/film2 on 2026-11-29. These notes distinguish what the source does from what Film III should inherit.

Source: https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/tree/main/film2

## Confirmed source facts

### Timeline and channel model

- Film II's timeline is film2/timeline.py.
- It defines 24 fps, 48 kHz audio, and a 109.0-second programme duration.
- Coordinates are listener-centred: x right, y forward, z up.
- It defines seven directional speaker vectors: FL, FR, TFL, TFR, C, SL, SR.
- The VBAP order is FL, FR, TFL, TFR, C, SL, SR.
- The eight-channel file order is FL, FR, C, LFE, TFL, TFR, SL, SR.
- The LFE is not one of the seven VBAP directions; it is handled separately.
- The timeline holds both scene boundaries and semantic sound/visual events.

### Audio implementation

- Film II's sound/dsp.py builds an eight-column bus: seven speaker buses plus LFE.
- It imports a VBAP implementation copied from Spatial-Lab, and includes panning, distance gain, spread, Doppler, filtering, reverberation, loudness, true-peak, and channel-order helpers.
- Film II's sound/mix.py builds scene-specific buses from the timeline, then combines and writes the eight-channel output.
- The mix source describes a true-peak target of -3 dBTP with no limiter. Treat this as Film II's current design choice, not a universal loudness specification.

### Visual and assembly implementation

- Film II's blender/render.py imports one scene module, resets Blender, configures Cycles or Eevee, builds the scene, and renders a specified frame range to EXR. It includes resume support, render settings, timing output, and an optional NVIDIA GPU path.
- Film II's blender/common.py provides scene reset, render-engine configuration, material/volume helpers, camera helpers, and animation-key utilities.
- The common helper describes scene-linear scale as 1.0 = 100 nits.
- Film II's assemble.py maps film time to rendered scene frames, blends overlapping scene layers, incorporates optional stock, creates HDR10 and SDR video, muxes multichannel audio, and emits a report including missing frames and flash-rate checks.
- Film II's tools/hdr.py implements a linear-nits to PQ/BT.2020 encoding path.

### Project state and caution

The Film II README calls it a work in progress and describes the rendered scenes as rough feasibility prototypes rather than final visual work. It also calls the film a “100 second” showcase, while the current timeline specifies 109.0 seconds. The timeline and code—not the rounded README description—are the relevant timing reference, and the discrepancy should be cleaned up if Film II is migrated.

## What Film III should reuse conceptually

1. A single shared timeline for picture and sound.
2. Explicit distinction between the seven VBAP directions and the separate LFE channel.
3. A deliberate conversion from spatial bus order to the final eight-channel file order.
4. Scene modules with explicit frame ranges and deterministic render settings.
5. Scene-linear intermediate frames and a separate assembly/mastering stage.
6. Frame completeness, peak, flash, and output reports.
7. Low-resolution feasibility tests before full renders.

## What Film III should not copy blindly

- **The scene list or narrative.** Film II's drop, rain, storm, gorge, sea, and space journey is its own concept. Film III needs an independent visual and emotional grammar.
- **The current calibration vectors.** Film II documents them as measured, but Film III must compare them with the latest Roomtone/Spatial-Lab profile before using them.
- **The master settings.** HDR10 metadata, peak values, tone curves, SDR transform, audio loudness, and true-peak limits must be validated for the current output chain and actual content.
- **Every helper abstraction.** The existence of a helper in Film II does not make it a stable cross-film API. Start with the smallest required Film III implementation.
- **CI rendering assumptions.** A one-frame or one-scene smoke render checks feasibility, not artistic quality or a complete build.

## Provenance

When this review was written, no Film II source had been copied into this repository. Film II has since been migrated with its history to `films/film2/` (2026-12-03), and its README now gives the 109-second duration. The review above describes the source as it stood on 2026-11-29.

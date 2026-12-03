# SDHT Cinematic Demos

Cinematic experiments for the Software-Defined Home Theatre (SDHT): spatial sound, room-aware playback, picture, mastering, and reproducible audiovisual production.

This repository is the home for the films and short demonstrations. It is not a general-purpose media framework. Shared modules should be extracted only after more than one film demonstrates a stable need for them.

## Current state

- Film III — The World That Listens: creative brief, timed storyboard, technical design, executable timeline, source-derived reference room profile, and a Blender-native 15-second scene.
- The Blender scene uses a 361×381 quad terrain, procedural basalt PBR material, Geometry Nodes wave deformation, volumetric atmosphere, area lighting, foreground outcrops, and a travelling dust front.
- The intended CI deliverables are an editable `.blend`, 360-frame 1280×720 Cycles render, separate 8-channel PCM24 audio, contact sheet, and render manifest.
- The matching 8-channel PCM24 audio remains a separate file so its layout is not hidden behind unverified playback metadata.
- Film II — Wavefront: One Drop: migrated with its history to `films/film2/`; rendered and released as [film2-v1](https://github.com/praveenchandrahas/SDHT-Cinematic-Demos/releases/tag/film2-v1).
- Film I remains a source pointer; it has not been migrated.
- The room profile and channel mapping remain reference-only until live channel identification is repeated through the actual playback chain.

## Films

| Film | Working title | Current source / state |
|---|---|---|
| I | Intro film | [Original intro source](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/tree/main/intro); migration pending |
| II | Wavefront: One Drop | 109 s one-shot film in `films/film2/`, rendered; HDR10/SDR + 5.1.2 in the [film2-v1 release](https://github.com/praveenchandrahas/SDHT-Cinematic-Demos/releases/tag/film2-v1) |
| III | The World That Listens | 15-second visual/audio proof; full film remains in pre-production |

## Design principles

1. Compose for the real 5.1.2 room, not a fictional 7.1.4 or 360-degree speaker dome.
2. Treat position, distance, height, dynamics, bass, reverberation, and silence as compositional decisions.
3. Keep one shared timeline for picture and sound.
4. Make the film, not a software demo. Procedural rendering is a means, not an ideology.
5. Validate actual encoded outputs and playback, not merely successful renders.
6. Record versions, seeds, asset provenance, settings, and source revision for production builds.

## Repository map

- `films/film1/` — source pointer for Film I.
- `films/film2/` — Film II source, migrated with its history.
- `films/film3/` — Film III production.
- `docs/` — cross-film engineering notes and reviews.
- `shared/` — reserved for proven common components; do not create abstractions speculatively.

## Film III: first executable checks

From the Film III directory:

    cd films/film3
    python3 -m pip install -r requirements.txt
    python3 -m unittest discover -s tests -v
    python3 -m sound.first_slice --out output/first_slice_5.1.2.wav
    blender --background --factory-startup --python blender/build_first_slice.py -- \\
      --out-dir output/blender_frames --width 1280 --height 720 --samples 24

The current planning timeline is 150 seconds at 24 fps and 48 kHz: 3,600 video frames and 7,200,000 audio samples. The rendered vertical slice is deliberately 15 seconds; it is not a claim that the full film has been produced. The Blender script writes a native scene, frame sequence, and manifest.

## Asset and output policy

Do not commit rendered frames, temporary audio, encoded films, downloaded stock footage, caches, or other large generated outputs. Keep source code, small authored assets, metadata, licences, and reproducibility manifests. External assets need explicit licence and provenance records before entering a production build.

See the Film III production plan, architecture, [room-profile review](docs/room-profile-review.md), and [first-slice review](docs/first-slice-review.md).

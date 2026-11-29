# SDHT Cinematic Demos

Cinematic experiments for the Software-Defined Home Theatre (SDHT): spatial sound, room-aware playback, picture, mastering, and reproducible audiovisual production.

This repository is the home for the films and short demonstrations. It is not a general-purpose media framework. Shared modules should be extracted only after more than one film demonstrates a stable need for them.

## Current state

- Film III — The World That Listens: creative brief, timed storyboard, technical design, an executable master timeline, and a source-derived reference room profile.
- Film I and Film II: source pointers only; neither has been migrated.
- A 15-second technical vertical slice has procedural audio and visual generators, with locally reviewed preview artefacts.
- The preview's visual treatment is not approved; the transformation still needs a stronger material/height-field treatment.
- The reference room profile and channel map remain unapproved for production playback. GitHub Actions run #4 now passes all 20 tests and builds/uploads the audio and visual proof artefacts.
- The reference room profile is not approved for production mixing until live channel identification is repeated through the intended playback path.

## Films

| Film | Working title | Current source / state |
|---|---|---|
| I | Intro film | [Original intro source](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/tree/main/intro); migration pending |
| II | Wavefront: One Drop | [Original Film II source](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/tree/main/film2); migration pending |
| III | The World That Listens | Pre-production is being developed here |

## Design principles

1. Compose for the real 5.1.2 room, not a fictional 7.1.4 or 360-degree speaker dome.
2. Treat position, distance, height, dynamics, bass, reverberation, and silence as compositional decisions.
3. Keep one shared timeline for picture and sound.
4. Make the film, not a software demo. Procedural rendering is a means, not an ideology.
5. Validate actual encoded outputs and playback, not merely successful renders.
6. Record versions, seeds, asset provenance, settings, and source revision for production builds.

## Repository map

- films/film1 and films/film2 — migration notes and source pointers.
- films/film3 — Film III production.
- docs — cross-film engineering notes.
- shared — reserved for proven common components; do not create abstractions speculatively.

## Film III: first executable check

From the Film III directory:

    cd films/film3
    python3 -m unittest discover -s tests -v

The current planning timeline is 150 seconds at 24 fps and 48 kHz: 3,600 video frames and 7,200,000 audio samples. The tests check sequence continuity, clock conversion, channel orders, the reference room-profile map, and 3D panner behaviour.

## Asset and output policy

Do not commit rendered frames, temporary audio, encoded films, downloaded stock footage, caches, or other large generated outputs. Keep source code, small authored assets, metadata, licences, and reproducibility manifests. External assets need explicit licence and provenance records before entering a production build.

See the Film III production plan, architecture, [room-profile review](docs/room-profile-review.md), and [first-slice review](docs/first-slice-review.md).

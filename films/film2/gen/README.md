# Generated joins: status and how to resume

An experiment, paused on 2026-12-03: replace Film II's CG-looking fall (the `sky` scene, 39.0–43.0 s) with a shot from a
video model, pinned to the rendered frames at both ends. The drop isn't sent to the model; it goes back on top later as
its own rendered layer. Design: the Claude Doc "Design: generated joins between rendered scenes (Film II experiment)".

## Where everything is

| What | Where |
|---|---|
| Code and manifest | this branch, `film2-gen-join` (not merged into `main`) |
| The window | `timeline.py`: `GENERATED`, checked by `_check_generated()` at import |
| End frames | `tools/anchors.py` writes them (drop inpainted); recorded with hashes in `gen/fall.json` |
| Generator | `tools/generate.py`, Gemini API (`gemini-omni-1.2-flash`), $1 cap kept in the manifest |
| Scoring | `tools/gen_review.py`: ends (stops, SSIM), motion, flicker, flashes; retimes the take to the window; writes contact sheets |
| Takes, sheets, end-frame PNGs | not in git: Google Drive `SDHT/film2-gen/` (13 files, 17.2 MB, verified), and locally `~/sdht-workspace/film2-build/gen/` |

The takes in Drive are checked by the sha256 in `gen/fall.json`. The end-frame PNGs can be rebuilt from the render:

```
python3 tools/anchors.py fall --frames <film2-render> --out <dir>
python3 tools/gen_review.py fall --frames <film2-render> --anchors <dir> --takes <dir>/takes --out <dir>/review
```

(in a venv with OpenEXR, OpenCV and NumPy, run from `films/film2`).

## What happened

1. End frames made and approved: 39.0 s (dim farmland, the river down the middle) and 43.0 s (the flat grey impact).
2. Gemini API: the key works, but Omni was refused because its free tier allows 0 requests a day. It needs billing on
   the AI Studio project. Nothing was spent. The key is kept outside the repo (`GEMINI_API_KEY` or
   `~/.config/gemini-api-key`) and must never be committed.
3. Instead, two takes were made in Google Flow (Frames mode, 16:9, Veo 3.1 Quality, x2 = 200 credits). Flow offered
   no length or resolution setting, and the downloads are 1080p, 24 fps, 7.85 s, with audio. The prompt was the one in
   `fall.json`, without its "Sound:" line.
4. **Both takes were rejected** (verdicts in `fall.json`):
   - Both ends match the end frames. Take 1 is the closer: it ends on the grey frame.
   - Mid-shot, the camera tilts from straight down to a view with the horizon.
   - The middle is far brighter and greener than the dim rendered fall.
   - Take 1 adds a splash and underwater frames. Take 2 ends on a horizon over the river instead of the grey frame.

## Known issues

- `gen_review.py`'s zoom (camera speed) measure reads 0 on these dark, soft frames, the rendered ones included. Fix it
  before relying on its `motion_*` pass marks; judge motion from the sheets until then.
- Flow marked Veo 3.1 Fast and Quality "Leaving 5 Dec" (2026). A later retry may have to use Omni 1.2 Flash, in Flow
  or through the API with billing on.

## To resume

1. Decide whether to retry. The proposal is two more takes (about 200 Flow credits), adding to the prompt:
   > The camera points straight down the entire time and never tilts up; no horizon or sky is ever visible. Keep the
   > dim, low-contrast light of the first frame throughout. No splash and no underwater view: the grey water simply
   > rises to fill the frame.
2. Record and score the new takes:
   1. Put them in the takes folder.
   2. Add them to `fall.json` the same way as t1 and t2.
   3. Run `gen_review.py`.
   4. Look at the sheets.
3. If a take passes:
   1. Build the drop-only layer (Blender `bpy`).
   2. Composite it over the take.
   3. Make a test cut of 36–46 s to watch at the seat.
4. Only then wire the chosen take into the build, fetched by its sha256.

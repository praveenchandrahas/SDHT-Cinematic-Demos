"""Verify and assemble parallel Blender frame chunks into one sequence."""
import argparse
import json
from pathlib import Path
import re
import shutil
from PIL import Image

FRAME_RE = re.compile(r"^frame_(\d{4})\.png$")


def assemble_frames(source_dir, output_dir, frame_count=360, scene_path=None, fps=24, samples=8):
    source_dir, output_dir = Path(source_dir), Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    found, duplicates = {}, []
    for path in source_dir.rglob("frame_*.png"):
        match = FRAME_RE.match(path.name)
        if not match:
            continue
        frame = int(match.group(1))
        if frame in found:
            duplicates.append(frame)
        else:
            found[frame] = path
    if duplicates:
        raise ValueError("duplicate frame numbers: " + ", ".join(map(str, sorted(set(duplicates)))))
    expected, actual = set(range(1, frame_count + 1)), set(found)
    missing, unexpected = sorted(expected-actual), sorted(actual-expected)
    if missing or unexpected:
        raise ValueError(f"frame sequence invalid; missing={missing[:12]}, unexpected={unexpected[:12]}")
    for frame in range(1, frame_count + 1):
        shutil.copy2(found[frame], output_dir / f"frame_{frame:04d}.png")
    with Image.open(output_dir / "frame_0001.png") as first:
        resolution = list(first.size)
    blend_name = None
    if scene_path:
        scene_path = Path(scene_path)
        if not scene_path.is_file():
            raise FileNotFoundError(f"editable Blender scene not found: {scene_path}")
        shutil.copy2(scene_path, output_dir / scene_path.name)
        blend_name = scene_path.name
    manifest = {
        "title": "The World That Listens — Film III",
        "status": "parallel Blender Cycles preview; look-development, not final master",
        "render_engine": "CYCLES CPU",
        "resolution": resolution,
        "frame_rate": fps,
        "duration_seconds": frame_count / float(fps),
        "frame_range": [1, frame_count],
        "frame_count": frame_count,
        "samples_per_pixel": samples,
        "denoising": "OpenImageDenoise",
        "scene_file": blend_name,
        "frames_verified": True,
        "frame_source_count": len(found),
        "notes": [
            "Frames were rendered in independent ranges and assembled in numeric order.",
            "Audio is a separate 8-channel PCM24 file; playback channel mapping is not yet live-approved.",
            "This preview is SDR and is not the final 150-second film."
        ]
    }
    (output_dir / "render_manifest.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="output/chunks")
    parser.add_argument("--out-dir", default="output/blender_frames")
    parser.add_argument("--scene", default="output/scene/film3_first_slice.blend")
    parser.add_argument("--frame-count", type=int, default=360)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--samples", type=int, default=8)
    args = parser.parse_args()
    result = assemble_frames(args.source, args.out_dir, args.frame_count, args.scene, args.fps, args.samples)
    print(f"Assembled {result['frame_count']} frames at {result['resolution'][0]}x{result['resolution'][1]} and verified continuity.")


if __name__ == "__main__":
    main()

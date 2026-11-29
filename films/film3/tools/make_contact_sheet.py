"""Create a labelled contact sheet from Blender's rendered PNG sequence."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", default="output/blender_frames")
    parser.add_argument("--out", default="output/film3_blender_contact.png")
    args = parser.parse_args()
    root = Path(args.frames)
    selected = [12, 48, 84, 120, 168, 192, 216, 252, 288, 324, 348, 359]
    thumbs = []
    for frame in selected:
        path = root / f"frame_{frame:04d}.png"
        if not path.exists():
            continue
        image = Image.open(path).convert("RGB")
        image.thumbnail((320, 180), Image.Resampling.LANCZOS)
        tile = Image.new("RGB", (320, 206), (5, 7, 10))
        tile.paste(image, ((320 - image.width) // 2, 0))
        ImageDraw.Draw(tile).text((10, 184), f"{(frame - 1) / 24.0:05.2f}s   frame {frame:03d}", fill=(210, 205, 190))
        thumbs.append(tile)
    if len(thumbs) != 12:
        raise RuntimeError(f"Expected 12 frames for contact sheet, found {len(thumbs)}")
    sheet = Image.new("RGB", (1280, 618), (3, 4, 6))
    for index, image in enumerate(thumbs):
        sheet.paste(image, ((index % 4) * 320, (index // 4) * 206))
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output, quality=95)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()

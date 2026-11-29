"""Render a 15-second silent visual proof for Film III.

This is a procedural look-development animatic, not the final Blender renderer.
It deliberately compresses the concept to test whether motif -> terrain ->
travelling disturbance reads clearly in one continuous visual passage.
"""

import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


WIDTH = 960
HEIGHT = 540
FPS = 24
DURATION_S = 15.0
FRAME_COUNT = int(FPS * DURATION_S)


def _gradient():
    y = np.linspace(0.0, 1.0, HEIGHT, dtype=np.float32)[:, None]
    x = np.linspace(0.0, 1.0, WIDTH, dtype=np.float32)[None, :]
    noise = (
        np.sin(x * 31.0 + y * 12.0)
        + 0.5 * np.sin(x * 73.0 - y * 27.0)
        + 0.25 * np.sin(x * 137.0 + y * 69.0)
    )
    base = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)
    base[:, :, 0] = 3.5 + y * 7.5 + noise * 0.5
    base[:, :, 1] = 5.0 + y * 8.0 + noise * 0.7
    base[:, :, 2] = 8.0 + y * 10.0 + noise * 0.9
    return np.clip(base, 0, 255).astype(np.uint8)


def _landscape(t):
    image = Image.new("RGB", (WIDTH, HEIGHT))
    pixels = np.empty((HEIGHT, WIDTH, 3), dtype=np.uint8)
    y = np.linspace(0.0, 1.0, HEIGHT, dtype=np.float32)[:, None]
    x = np.linspace(0.0, 1.0, WIDTH, dtype=np.float32)[None, :]
    sky = np.broadcast_to(y < 0.59, (HEIGHT, WIDTH))
    pixels[:, :, 0] = np.clip(7 + 13 * y + 2 * np.sin(x * 4.0), 0, 255)
    pixels[:, :, 1] = np.clip(10 + 16 * y + 2 * np.sin(x * 3.0), 0, 255)
    pixels[:, :, 2] = np.clip(15 + 21 * y + 3 * np.sin(x * 3.0), 0, 255)
    # Mineral ground: a fine, low-contrast material field.
    texture = (
        np.sin(x * 57.0 + y * 13.0)
        + 0.55 * np.sin(x * 131.0 - y * 42.0)
        + 0.2 * np.sin(x * 211.0 + y * 87.0)
    )
    ground = ~sky
    pixels[:, :, 0][ground] = np.clip(
        18 + 16 * y.repeat(WIDTH, axis=1)[ground] + 3.0 * texture[ground], 0, 255
    )
    pixels[:, :, 1][ground] = np.clip(
        19 + 17 * y.repeat(WIDTH, axis=1)[ground] + 3.2 * texture[ground], 0, 255
    )
    pixels[:, :, 2][ground] = np.clip(
        20 + 16 * y.repeat(WIDTH, axis=1)[ground] + 3.0 * texture[ground], 0, 255
    )
    image = Image.fromarray(pixels, mode="RGB")
    draw = ImageDraw.Draw(image)

    # A single place: overlapping ridges, not a travelogue of unrelated locations.
    xs = np.arange(WIDTH)
    for layer, (base, amp, f1, f2, phase, color) in enumerate([
        (321, 21, 0.010, 0.023, 0.0, (23, 28, 31)),
        (354, 27, 0.008, 0.018, 1.1, (28, 31, 31)),
        (394, 34, 0.006, 0.014, 2.2, (32, 34, 32)),
    ]):
        ridge = (
            base
            + amp * np.sin(xs * f1 + phase)
            + amp * 0.55 * np.sin(xs * f2 - phase)
            + 7.0 * np.sin(xs * 0.003 + phase)
        )
        points = [(int(xv), int(yv)) for xv, yv in zip(xs, ridge)]
        draw.polygon(
            [(0, HEIGHT), *points, (WIDTH, HEIGHT)],
            fill=color,
        )
        draw.line(points, fill=(64 + layer * 5, 61 + layer * 5, 52 + layer * 4), width=1)

    # Topographic seams preserve the opening's curved motif in the material.
    for index in range(11):
        y0 = 414 + index * 12
        points = []
        for xv in range(0, WIDTH + 1, 8):
            yv = y0 + 8 * np.sin(xv * (0.006 + index * 0.00025) + index * 0.65)
            yv += 3 * np.sin(xv * 0.021 - index * 0.2)
            points.append((xv, int(yv)))
        draw.line(points, fill=(53 + index, 52 + index, 46 + index // 2), width=1)

    # A faint atmospheric horizon; avoid neon edges and exaggerated lens flares.
    horizon_glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(horizon_glow)
    gd.line((0, 314, WIDTH, 314), fill=(126, 105, 73, 20), width=2)
    horizon_glow = horizon_glow.filter(ImageFilter.GaussianBlur(14))
    image = Image.alpha_composite(image.convert("RGBA"), horizon_glow).convert("RGB")
    return image


def render_frame(frame):
    t = frame / FPS
    base = Image.fromarray(_gradient(), mode="RGB")
    draw = ImageDraw.Draw(base)
    centre = (WIDTH // 2, HEIGHT // 2)

    # The seed point is present throughout; its visual identity never changes.
    point_alpha = float(np.clip((t - 0.15) / 0.7, 0.0, 1.0))
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    if point_alpha > 0:
        glow_draw.ellipse(
            (centre[0] - 23, centre[1] - 23, centre[0] + 23, centre[1] + 23),
            fill=(170, 137, 91, int(45 * point_alpha)),
        )
        glow_draw.ellipse(
            (centre[0] - 5, centre[1] - 5, centre[0] + 5, centre[1] + 5),
            fill=(225, 209, 169, int(220 * point_alpha)),
        )
    glow = glow.filter(ImageFilter.GaussianBlur(16))
    base = Image.alpha_composite(base.convert("RGBA"), glow)
    draw = ImageDraw.Draw(base)

    if t < 7.0:
        # Concentric returns spread from the point; interference bends the rings.
        elapsed = max(0.0, t - 1.1)
        for ring in range(7):
            radius = elapsed * 95.0 - ring * 72.0
            if radius <= 5 or radius > 520:
                continue
            fade = int(max(8, 76 - ring * 7) * np.clip(1.0 - radius / 650.0, 0.15, 1.0))
            wobble = 3.0 + ring * 0.7
            box = (
                centre[0] - radius - wobble,
                centre[1] - radius * 0.68 - wobble,
                centre[0] + radius + wobble,
                centre[1] + radius * 0.68 + wobble,
            )
            draw.ellipse(box, outline=(166, 145, 106, fade), width=1)
        if t > 2.7:
            # A second returning contour introduces interference rather than a UI visualiser.
            offset = int((t - 2.7) * 45)
            for ring in range(5):
                radius = (t - 2.7) * 100 - ring * 65
                if radius > 4 and radius < 360:
                    alpha = int(48 * (1.0 - radius / 420.0))
                    draw.ellipse(
                        (centre[0] + offset - radius, centre[1] + 25 - radius * 0.7,
                         centre[0] + offset + radius, centre[1] + 25 + radius * 0.7),
                        outline=(134, 130, 108, max(4, alpha)),
                        width=1,
                    )

        # After five seconds the wave contours start inheriting terrain-like curvature.
        if t > 4.6:
            world = _landscape(t)
            alpha = int(255 * np.clip((t - 4.6) / 2.3, 0.0, 1.0))
            base = Image.blend(base.convert("RGB"), world, alpha / 255.0).convert("RGBA")
            draw = ImageDraw.Draw(base)
    else:
        base = _landscape(t).convert("RGBA")
        draw = ImageDraw.Draw(base)

    if 7.0 <= t <= 13.8:
        # Held wide frame. A travelling disturbance crosses the one environment.
        u = (t - 7.0) / 6.8
        wave_x = int(-150 + u * (WIDTH + 300))
        horizon_y = 340
        radius = 74 + 34 * np.sin(u * np.pi)
        wave = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        wd = ImageDraw.Draw(wave)
        wd.ellipse(
            (wave_x - radius, horizon_y - radius * 0.52,
             wave_x + radius, horizon_y + radius * 0.52),
            outline=(187, 154, 105, 72),
            width=2,
        )
        wd.ellipse(
            (wave_x - radius * 0.62, horizon_y - radius * 0.34,
             wave_x + radius * 0.62, horizon_y + radius * 0.34),
            outline=(154, 134, 102, 46),
            width=1,
        )
        wave = wave.filter(ImageFilter.GaussianBlur(1.2))
        base = Image.alpha_composite(base.convert("RGBA"), wave)
        draw = ImageDraw.Draw(base)
        # Small grains respond after the passing front, with a fixed deterministic pattern.
        rng = np.random.default_rng(1907)
        particle_left = max(0, wave_x - 150)
        particle_right = min(WIDTH, wave_x + 80)
        # The front begins off-screen. Do not sample an empty/reversed interval
        # until the affected region intersects the image.
        if particle_right > particle_left:
            for _ in range(50):
                px = int(rng.uniform(particle_left, particle_right))
                py = int(rng.uniform(355, HEIGHT))
                draw.ellipse((px, py, px + 1, py + 1), fill=(154, 135, 101, 65))

    if t > 13.7:
        # The landscape contracts towards the same central point; this is a test motif,
        # not a proposed final edit transition.
        u = float(np.clip((t - 13.7) / 1.3, 0.0, 1.0))
        world = base.convert("RGB").resize((int(WIDTH * (1.0 - 0.58 * u)),
                                             int(HEIGHT * (1.0 - 0.58 * u))),
                                            Image.Resampling.LANCZOS)
        contracted = Image.new("RGB", (WIDTH, HEIGHT), (2, 3, 5))
        contracted.paste(world, ((WIDTH - world.width) // 2, (HEIGHT - world.height) // 2))
        base = Image.blend(base.convert("RGB"), contracted, u).convert("RGBA")
        draw = ImageDraw.Draw(base)
        radius = int(3 + 8 * u)
        draw.ellipse((centre[0] - radius, centre[1] - radius,
                      centre[0] + radius, centre[1] + radius),
                     fill=(216, 198, 158, int(210 * u)))

    return base.convert("RGB")


def render_video(output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg is required to encode the preview MP4")

    with tempfile.TemporaryDirectory(prefix="film3-first-slice-") as temp:
        temp_path = Path(temp)
        for frame in range(FRAME_COUNT):
            render_frame(frame).save(temp_path / f"frame_{frame:05d}.png", optimize=False)
        command = [
            ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-framerate", str(FPS), "-i", str(temp_path / "frame_%05d.png"),
            "-frames:v", str(FRAME_COUNT), "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(output_path),
        ]
        subprocess.run(command, check=True)

    print(f"Wrote {output_path} ({FRAME_COUNT} frames, {DURATION_S:.1f} s, {WIDTH}x{HEIGHT})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="output/first_slice_visual.mp4")
    args = parser.parse_args()
    render_video(args.out)


if __name__ == "__main__":
    main()

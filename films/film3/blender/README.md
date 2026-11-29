# Blender-native first slice

This is the editable Blender scene implementation for the first 15 seconds of *The World That Listens*.

## Runtime

The production target is Blender 5.2.5 LTS, Cycles CPU, and OpenImageDenoise. The GitHub Actions workflow downloads the official Blender 5.2.5 Linux archive for its reproducible preview build.

## Build locally

From `films/film3/`:

    blender --background --factory-startup \
      --python blender/build_first_slice.py -- \
      --out-dir output/blender_frames \
      --width 1280 --height 720 --fps 24 --samples 24

The hosted CI preview uses 8 Cycles samples with OpenImageDenoise to fit the available CPU budget. For a local quality render, use 24–32 samples (or higher) on a suitable workstation. The hosted preview uses a bounded atmosphere and biased Cycles volume ray marching (2.5× step rate, 256 maximum steps) to keep the 360-frame render practical. This is a preview optimization, not the final volume-quality setting. This writes an editable `film3_first_slice.blend`, a PNG sequence, and a JSON render manifest. Encode the PNG sequence with:

    ffmpeg -framerate 24 -start_number 1 \
      -i output/blender_frames/frame_%04d.png \
      -frames:v 360 -an -c:v libx264 -preset slow -crf 17 \
      -pix_fmt yuv420p output/film3_blender_cinematic_preview.mp4

## Scene construction

- A 361 × 381 quad height field forms one continuous basin, layered rock ribs and a distant escarpment.
- A procedural Principled BSDF material combines large-scale colour variation, roughness variation and two bump scales.
- Geometry Nodes use Scene Time to create an expanding radial surface wave and a second pressure front moving from left to right.
- A mesh of suspended mineral grains travels with the second front.
- Scattered basalt outcrops provide foreground scale.
- Broad warm key, cool fill and distant rim lights shape the surface; a bounded Principled Volume surrounds the basin to create atmospheric depth without integrating haze to the camera far clip.
- A low wide camera moves slightly forward, then contracts towards the originating point.

## Scope and limitations

This is a 15-second look-development scene, not the final 150-second film. It is currently an SDR preview; it does not yet generate scene-linear EXR, HDR10 metadata, or a calibrated projector grade. The audio is delivered separately as 8-channel PCM24 because the physical playback mapping still requires live channel identification.

A successful render is not perceptual approval. Review the contact sheet and encoded video, then judge it on the actual screen before scaling up.

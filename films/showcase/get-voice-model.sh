#!/bin/bash
# Downloads the text-to-speech model (Kokoro-82M, about 355 MB, Apache-2.0) into ./models and checks it.
# The same files as film I (Software-Defined-Home-Theatre/intro).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p models
base=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  [ -f "models/$f" ] || curl -fL -o "models/$f" "$base/$f"
done
(cd models && sha256sum -c ../voice-model.sha256)

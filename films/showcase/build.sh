#!/bin/bash
# Builds the preview cut: voice, mix, picture (two halves in parallel), then one file with the 5.1.2 mix.
# usage: ./build.sh [voice-name]     (default af_heart; run ./get-voice-model.sh once first)
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p output
python3 score.py
python3 voice.py ${1:+"$1"}
python3 audio.py output/mix.wav output/vo
python3 picture.py output/pic-a.mkv --from 0 --to 205 &
python3 picture.py output/pic-b.mkv --from 205 --to 410 &
wait
printf "file 'pic-a.mkv'\nfile 'pic-b.mkv'\n" > output/parts.txt
ffmpeg -v error -y -f concat -safe 0 -i output/parts.txt -i output/mix.wav -map 0:v -map 1:a -c:v copy \
  -c:a flac -sample_fmt s32 -bits_per_raw_sample 24 -channel_layout 7.1 \
  -metadata title="Wavefront: Resonance (preview)" output/resonance-preview.mkv
echo "wrote output/resonance-preview.mkv"

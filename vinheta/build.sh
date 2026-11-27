#!/usr/bin/env bash
# Gera Sensacional_Gladstone_Show.mp4 (requer node + playwright, python3 + numpy + scipy, ffmpeg)
set -e
cd "$(dirname "$0")"
rm -rf frames
python3 audio.py trilha.wav
node render.js
ffmpeg -loglevel error -y -framerate 30 -i frames/f%04d.png -i trilha.wav \
  -af "loudnorm=I=-14:TP=-1.0:LRA=11" -ar 44100 \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -profile:v high \
  -c:a aac -b:a 192k -movflags +faststart -shortest ../Sensacional_Gladstone_Show.mp4
echo "Pronto: Sensacional_Gladstone_Show.mp4"

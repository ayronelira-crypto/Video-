#!/usr/bin/env bash
# Monta "Ouvidoria Digital Patu.mp4". Uso: ./build.sh PASTA_DOS_VIDEOS PASTA_TEMP  (vídeos nomeados 3355.mov, 3359.mov, ...)
set -e; IN=$(realpath "$1"); mkdir -p "$2"; T=$(realpath "$2"); cd "$(dirname "$0")"
if [ -z "$SO_FINAL" ]; then
python3 timeline.py; python3 base.py "$IN" "$T"; python3 trilha.py "$T"
rm -rf "$T/ov"; for i in 0 1 2 3; do node render.js "$T/ov" $i 4 & done; wait; fi
ffmpeg -v error -y -i "$T/base.mp4" -framerate 30 -i "$T/ov/%05d.png" -i "$T/mix.wav" -filter_complex \
 "[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva420p[o];[0:v][o]overlay=format=yuv420,format=yuv420p[v]" -map "[v]" -map 2:a -shortest \
 -c:v libx264 -preset fast -crf 20 -maxrate 7M -bufsize 14M -profile:v high -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
 -c:a aac -b:a 192k -movflags +faststart "../Ouvidoria Digital Patu.mp4"

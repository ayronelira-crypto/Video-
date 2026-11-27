#!/usr/bin/env bash
# Gera Sensacional_Gleidston_Show_Abertura.mp4 (versão cinematográfica, 30 s).
# Uso: ./build_pro.sh /caminho/dos/videos
set -e
cd "$(dirname "$0")"
python3 pro.py "${1:?informe a pasta dos vídeos}"
node render_montagem.js ../Sensacional_Gleidston_Show_Abertura.mp4 pro.html build_pro 7

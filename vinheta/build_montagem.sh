#!/usr/bin/env bash
# Gera Gleidston_Melhores_Momentos.mp4 a partir da pasta com os vídeos originais.
# Uso: ./build_montagem.sh /caminho/dos/videos
set -e
cd "$(dirname "$0")"
python3 montagem.py "${1:?informe a pasta dos vídeos}"
node render_montagem.js

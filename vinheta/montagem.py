"""Monta a "vinheta da vida" do Gleidston: abertura de auditório, os melhores
momentos dos vídeos com legendas, o bordão e o encerramento.

Etapas:
  1. define a linha do tempo (alinhada a quadros de 30 fps);
  2. grava montagem_timeline.js (lido pela animação montagem.html);
  3. corta e normaliza os trechos e gera base.mp4 (vídeo + áudio original);
  4. sintetiza a trilha (música, efeitos) em musica.wav.

Uso: python3 montagem.py PASTA_DOS_VIDEOS
"""
import glob
import json
import os
import subprocess
import sys

import numpy as np
from scipy.io import wavfile

from synth import *

FPS = 30
SRC = sys.argv[1] if len(sys.argv) > 1 else '../videos'
WORK = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build')
os.makedirs(WORK, exist_ok=True)


def src(prefix):
    m = [p for p in glob.glob(os.path.join(SRC, '*.mp4')) if prefix in os.path.basename(p)]
    if not m:
        sys.exit(f'vídeo não encontrado: {prefix}')
    return m[0]


def fr(x):  # segundos -> quadros
    return int(round(x * FPS))


INTRO = fr(6.0)
FINALE = fr(3.4)

# (arquivo, início, duração, legenda, emoji, zoom (cx, cy, z) ou None)
MOMENTOS = [
    ('20230930_230831', 0.0, 1.9, 'PIKACHU EM CRISE', '⚡', None),
    ('20260221_210520', 0.5, 1.9, 'O GALÃ DO ELEVADOR', '👅', None),
    ('20260912_234213', 8.0, 2.2, 'SEU UBER CHEGOU!', '🚗', None),
    ('20250405_035408', 2.3, 2.5, 'ATLETA OLÍMPICO', '🥇', (0.5, 0.52, 1.6)),
    ('20250405_035214', 7.2, 2.0, 'MODO NINJA', '🥷', None),
    ('20261121_222340', 4.2, 1.8, 'CARONA, ALGUÉM?', '👍', None),
    ('20261121_222340', 14.45, 1.3, 'NINGUÉM PAROU', '😂', None),
    ('20251129_213802', 2.0, 2.5, 'PÉ DE VALSA', '💃', None),
    ('20240106_194615', 0.0, 2.0, 'PASSINHO PATENTEADO', '🕺', None),
    ('20260101_020345', 1.0, 2.2, 'SUCESSO DE PÚBLICO', '🔥', None),
    ('20250419_011504', 4.6, 2.2, 'NEM A CHUVA PARA', '☔', None),
    ('20260801_013651', 5.0, 2.6, 'FIM DE FESTA', '🥴', None),
    ('20260221_210520', 10.4, 1.6, 'SEM FILTRO', '🤪', None),
]
KARAOKE = ('20260731_214732', 8.6, 4.4)
SELFIE = ('20250823_222125', 3.4, 3.0)

# ---------- 1. linha do tempo ----------
segs = []
f = INTRO
for (name, ss, d, cap, emo, zoom) in MOMENTOS:
    n = fr(d)
    segs.append(dict(kind='clip', name=name, ss=ss, frames=n, start=f / FPS, dur=n / FPS,
                     caption=cap, emoji=emo, zoom=zoom))
    f += n
for kind, (name, ss, d) in (('karaoke', KARAOKE), ('selfie', SELFIE)):
    n = fr(d)
    segs.append(dict(kind=kind, name=name, ss=ss, frames=n, start=f / FPS, dur=n / FPS, zoom=None))
    f += n
FINALE_AT = f / FPS
TOTAL = (f + FINALE) / FPS
timeline = dict(intro=INTRO / FPS, finale=FINALE_AT, total=TOTAL, segs=segs)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'montagem_timeline.js'), 'w') as fh:
    fh.write('window.TIMELINE = ' + json.dumps(timeline, ensure_ascii=False, indent=1) + ';\n')
print(f'duração total: {TOTAL:.2f} s')

# ---------- 2. vídeo base ----------
def run(cmd):
    subprocess.run(cmd, check=True)


def black(path, frames):
    run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', f'color=black:s=1080x1920:r={FPS}',
         '-frames:v', str(frames), '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', path])


parts = []
p = os.path.join(WORK, 's00_intro.mp4')
black(p, INTRO)
parts.append(p)
for i, s in enumerate(segs, 1):
    vf = 'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920'
    if s['zoom']:
        cx, cy, z = s['zoom']
        w, h = int(1080 / z) // 2 * 2, int(1920 / z) // 2 * 2
        vf += f',crop={w}:{h}:{int(cx * 1080 - w / 2)}:{int(cy * 1920 - h / 2)},scale=1080:1920'
    vf += f',fps={FPS},setsar=1,format=yuv420p'
    af = ('aresample=44100,aformat=channel_layouts=stereo,loudnorm=I=-19:TP=-2:LRA=11,'
          f'aresample=44100,apad,atrim=0:{s["dur"]},afade=t=in:d=0.03,afade=t=out:st={s["dur"] - 0.05}:d=0.05')
    p = os.path.join(WORK, f's{i:02d}_{s["kind"]}.mp4')
    run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', str(s['ss']), '-i', src(s['name']),
         '-vf', vf + ',tpad=stop_mode=clone:stop_duration=1', '-an', '-frames:v', str(s['frames']),
         '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-r', str(FPS), p])
    parts.append(p)
    # áudio original do trecho, em WAV, posicionado depois amostra a amostra
    s['wav'] = os.path.join(WORK, f's{i:02d}.wav')
    run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', str(s['ss']), '-i', src(s['name']),
         '-vn', '-af', af, '-t', f"{s['dur']:.4f}", '-ac', '2', '-ar', '44100', s['wav']])
p = os.path.join(WORK, 's99_finale.mp4')
black(p, FINALE)
parts.append(p)
lst = os.path.join(WORK, 'lista.txt')
with open(lst, 'w') as fh:
    fh.writelines(f"file '{x}'\n" for x in parts)
run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst,
     '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', '-r', str(FPS),
     '-an', '-frames:v', str(f + FINALE), os.path.join(WORK, 'base.mp4')])
print('base.mp4 ok')

# áudio original de todos os trechos numa trilha só (falas.wav)
addv, VL, VR, _ = mixer(TOTAL)
for s in segs:
    _, a = wavfile.read(s['wav'])
    a = a.astype(float) / 32768
    i0 = int(round(s['start'] * SR))
    n = min(len(a), int(round(s['dur'] * SR)), len(VL) - i0)
    VL[i0:i0 + n] += a[:n, 0]
    VR[i0:i0 + n] += a[:n, 1]
wavfile.write(os.path.join(WORK, 'falas.wav'), SR,
              (np.clip(np.stack([VL, VR], axis=1), -1, 1) * 32767).astype(np.int16))
print('falas.wav ok')

# ---------- 3. trilha ----------
add, L, R, N = mixer(TOTAL)
rngm = np.random.default_rng(3)

# abertura (0–6 s)
for k in range(21):
    add(tick(), 0.2 + k * (1.1 / 21), pan=(-0.2 if k < 8 else 0.2))
pad_t = tt(1.8)
pad = sum(np.sin(2 * np.pi * note(n) * pad_t) for n in (45, 52, 57, 60))
add(lp(pad, 800) * env(1.8, 0.4, 0.3) * 0.07, 0.0)
add(whoosh(0.35), 1.3, 0.8)
add(boing(150, 0.6), 1.6, 0.9)
add(kick(), 1.6, 0.8)
t = 1.7
while t < 2.98:
    k = (t - 1.7) / 1.3
    add(snare(0.25 + 0.75 * k ** 1.5), t, pan=rngm.uniform(-0.3, 0.3))
    t += 1 / (14 + 14 * k)
add(crash(3.0), 3.0)
add(kick(), 3.0, 1.2)
for k in range(3):
    add(brass([note(67)], 0.11, 0.6), 3.0 + k * 0.12)
add(brass([note(60), note(64), note(67), note(72)], 0.7, 0.75), 3.36)
add(boing(220, 0.5), 3.6, 0.7)
add(kick(), 3.6, 1.0)
add(brass([note(65), note(69), note(72)], 0.22, 0.6), 3.95)
add(brass([note(67), note(71), note(74)], 0.22, 0.6), 4.2)
add(boing(300, 0.45), 4.2, 0.6)
add(crash(1.5), 4.45, 0.5)
add(brass([note(60), note(64), note(67), note(72), note(76)], 0.6, 0.8), 4.45)
add(applause(2.6) * env(2.6, 0.2, 1.0), 3.05, 0.9)
for w in (3.4, 4.0, 5.0):
    whistle(add, w, rngm.uniform(1500, 2100))

# batida de auditório durante os momentos (baixa, para não cobrir o áudio original)
K0 = next(s for s in segs if s['kind'] == 'karaoke')
S0 = next(s for s in segs if s['kind'] == 'selfie')
BED = 0.45
beat = 60 / 128
bass_line = [36, 36, 43, 43, 41, 41, 43, 47]
stabs = [(60, 64, 67), (60, 64, 67), (59, 62, 67), (59, 62, 67),
         (60, 65, 69), (60, 65, 69), (62, 67, 71), (62, 65, 71)]
mel = [(72, 0.5), (74, 0.5), (76, 1.0), (79, 1.0), (76, 0.5), (74, 0.5), (72, 2.0),
       (74, 0.5), (76, 0.5), (77, 1.0), (79, 1.0), (81, 1.0), (79, 2.0)]


def groove(a, b, gain):
    n = 0
    while a + n * beat < b - 0.05:
        tb = a + n * beat
        add(kick(), tb, 0.9 * gain)
        if n % 2 == 1:
            add(clap(), tb, 0.8 * gain)
        add(hat(), tb + beat / 2, 0.8 * gain, pan=0.3)
        bi = (n // 2) % len(bass_line)
        add(bass(note(bass_line[bi]), beat * 0.45), tb, gain)
        add(bass(note(bass_line[bi] + 12), beat * 0.3), tb + beat / 2, 0.7 * gain)
        if n % 2 == 1:
            add(brass([note(x) for x in stabs[bi]], beat * 0.3, 0.45, 3500), tb + beat / 2, gain)
        n += 1
    tm, i = a + 2 * beat, 0
    while True:
        nn, ln = mel[i % len(mel)]
        if tm + ln * beat > b - 0.05:
            break
        add(brass([note(nn)], ln * beat * 0.9, 0.35, 3000), tm, gain * 0.8, pan=-0.15)
        tm += ln * beat
        i += 1


groove(5.0, K0['start'], BED)
# efeitos nos cortes e nas legendas
for s in segs:
    if s['kind'] != 'clip':
        continue
    add(whoosh(0.25), s['start'] - 0.2, 0.45)
    add(boing(rngm.uniform(160, 320), 0.4), s['start'] + 0.15, 0.35)

# bordão sobre o karaokê
K = K0['start']
add(whoosh(0.45), K - 0.4, 0.8)
add(crash(1.0), K, 0.5)
add(kick(), K + 0.15, 1.0)
add(boing(170, 0.5), K + 0.15, 0.6)           # SOU
add(kick(), K + 0.5, 1.0)
add(brass([note(60), note(67), note(72)], 0.3, 0.5), K + 0.5)  # SENSACION
A0, A1 = K + 0.9, K + 3.3
add(vowel_aaa(A1 - A0, 196, 523), A0, 1.3)
add(vowel_aaa(A1 - A0, 294, 784) * 0.4, A0)
t = A0
while t < A1 - 0.02:
    k = (t - A0) / (A1 - A0)
    add(snare(0.15 + 0.6 * k ** 1.5), t, 0.8, pan=rngm.uniform(-0.3, 0.3))
    t += 1 / (12 + 16 * k)
for k in range(9):
    add(tick() * 1.5, A0 + k * ((A1 - A0 - 0.1) / 9))
add(crash(2.5), A1, 1.1)                      # L!
add(kick(), A1, 1.4)
add(brass([note(48), note(60), note(64), note(67), note(72)], 1.1, 0.9, 3200), A1)
add(applause(3.0) * env(3.0, 0.05, 1.2), A1, 1.0)
for w in (A1 + 0.2, A1 + 0.7):
    whistle(add, w, rngm.uniform(1600, 2200))

# selfie: festa volta
groove(S0['start'], FINALE_AT, BED * 0.8)

# encerramento
F = FINALE_AT
add(whoosh(0.4, up=False), F - 0.35, 0.6)
add(kick(), F + 0.05, 1.2)
for k, n in enumerate([67, 72, 76, 79]):
    add(brass([note(n)], 0.16, 0.6), F + 0.05 + k * 0.13)
add(brass([note(n) for n in (48, 60, 64, 67, 72, 76)], 2.2, 0.9, 3000), F + 0.6)
add(crash(2.2), F + 0.6, 0.8)
add(kick(), F + 0.6, 1.3)
add(applause(2.6) * env(2.6, 0.05, 1.4), F + 0.3, 0.8)

mix = np.stack([L, R], axis=1)
fo = int(0.35 * SR)
mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.9
wavfile.write(os.path.join(WORK, 'musica.wav'), SR, (mix * 32767).astype(np.int16))
print('musica.wav ok')

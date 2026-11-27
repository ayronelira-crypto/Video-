"""Abertura cinematográfica do SENSACIONAL GLEIDSTON SHOW (30 s, 9:16).

Conceito: estrutura de trailer de série de prestígio. Blocos de momentos
cortados no tempo da música, intercalados por cartelas de narração que
constroem a expectativa até o bordão. Preto e dourado, correção de cor
unificada, câmera lenta real nos vídeos gravados a 120 fps, granulação.
O humor nasce do contraste entre a solenidade e os momentos.

Gera em build_pro/:
  base.mp4   vídeo (trechos tratados e trechos pretos das cartelas)
  falas.wav  áudio original dos trechos, posicionado amostra a amostra
  musica.wav trilha de trailer
e o arquivo pro_timeline.js lido por pro.html.

Uso: python3 pro.py PASTA_DOS_VIDEOS
"""
import glob
import json
import os
import subprocess
import sys

import numpy as np
from scipy import signal
from scipy.io import wavfile

from synth import SR, tt, env, lp, hp, bp, note, applause

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else '../videos'
WORK = os.path.join(HERE, 'build_pro')
os.makedirs(WORK, exist_ok=True)
FPS = 30
BEAT = 0.5  # 120 BPM; todos os cortes caem no tempo


def fr(x):
    return int(round(x * FPS))


def src(stamp):
    m = [p for p in glob.glob(os.path.join(SRC, '*.mp4')) if stamp in os.path.basename(p)]
    if not m:
        sys.exit(f'vídeo não encontrado: {stamp}')
    return m[0]


# ---------------- roteiro ----------------
# clip: (arquivo, início na fonte, duração na tela, epíteto, velocidade, zoom)
#   velocidade 0.5 = câmera lenta real (somente nos vídeos gravados a 120 fps)
# card: (linha branca, linha dourada, duração)
INTRO = 3.0
ROTEIRO = [
    ('clip', '20230930_230831', 0.25, 1.5, 'A CRISE', 0.5, None),
    ('clip', '20260221_210520', 0.70, 1.5, 'O GALÃ', 0.5, None),
    ('clip', '20260912_234213', 8.4, 1.0, 'O EXECUTIVO', 1, None),
    ('card', 'ELE NÃO SEGUE', 'REGRAS.', 1.0),
    ('clip', '20250405_035408', 2.6, 1.5, 'O ATLETA', 1, (0.5, 0.52, 1.6)),
    ('clip', '20250405_035214', 7.7, 1.0, 'O ESTRATEGISTA', 1, None),
    ('clip', '20261121_222340', 4.4, 1.0, 'O VIAJANTE', 1, None),
    ('clip', '20251129_213802', 2.3, 1.5, 'O DANÇARINO', 1, None),
    ('card', 'ELE NÃO CONHECE', 'LIMITES.', 1.0),
    ('clip', '20260101_020345', 1.8, 1.5, 'O ÍDOLO', 0.5, None),
    ('clip', '20250419_011504', 5.0, 1.0, 'O INCANSÁVEL', 1, None),
    ('clip', '20260801_013651', 5.4, 1.5, 'O SOBREVIVENTE', 1, None),
    ('clip', '20260221_210520', 10.7, 1.0, 'O IMPREVISÍVEL', 1, None),
    ('card', 'E AGORA, ELE TEM', 'ALGO A DIZER.', 1.0),
    ('karaoke', '20260731_214732', 8.6, 4.5),
    ('selfie', '20250823_222125', 3.6, 1.5),
]
TITLE = 4.0

segs = []
t = INTRO
num = 0
for item in ROTEIRO:
    kind = item[0]
    if kind == 'clip':
        _, stamp, ss, d, ep, speed, zoom = item
        num += 1
        s = dict(kind=kind, stamp=stamp, ss=ss, dur=d, title=ep, num=f'{num:02d}', speed=speed,
                 zoom=zoom, vol=0.0 if speed < 1 else 0.3)
    elif kind == 'card':
        _, l1, l2, d = item
        s = dict(kind=kind, line1=l1, line2=l2, dur=d)
    else:
        _, stamp, ss, d = item
        s = dict(kind=kind, stamp=stamp, ss=ss, dur=d, speed=1, zoom=None,
                 vol=1.0 if kind == 'karaoke' else 0.9, title='A LENDA' if kind == 'selfie' else '',
                 num='∞')
    s['start'] = t
    s['frames'] = fr(s['dur'])
    segs.append(s)
    t += s['dur']
TITLE_AT = t
TOTAL = t + TITLE
assert abs(TOTAL - 30.0) < 1e-6, TOTAL
with open(os.path.join(HERE, 'pro_timeline.js'), 'w') as fh:
    fh.write('window.TIMELINE = ' + json.dumps(dict(intro=INTRO, title=TITLE_AT, total=TOTAL, segs=segs),
                                              ensure_ascii=False, indent=1) + ';\n')
print(f'duração: {TOTAL:.1f} s, cartela final em {TITLE_AT:.1f} s')


# ---------------- vídeo ----------------
def run(cmd):
    subprocess.run(cmd, check=True)


# correção de cor unificada: menos saturação, contraste de cinema,
# sombras levemente frias e altas luzes quentes
GRADE = ('eq=contrast=1.18:saturation=0.68:gamma=0.95:brightness=-0.015,'
         'colorbalance=rs=-0.05:gs=-0.01:bs=0.06:rm=0.03:bm=-0.02:rh=0.07:gh=0.03:bh=-0.06,'
         "curves=all='0/0.02 0.25/0.21 0.5/0.5 0.75/0.79 1/0.97'")


def black(path, frames):
    run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', f'color=black:s=1080x1920:r={FPS}',
         '-frames:v', str(frames), '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', path])


parts = [os.path.join(WORK, 's00.mp4')]
black(parts[0], fr(INTRO))
for i, s in enumerate(segs, 1):
    p = os.path.join(WORK, f's{i:02d}.mp4')
    parts.append(p)
    n = s['frames']
    if s['kind'] == 'card':
        black(p, n)
        continue
    sp = s['speed']
    vf = f'setpts={1 / sp:.3f}*(PTS-STARTPTS),'
    vf += 'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920'
    if s['zoom']:
        cx, cy, z = s['zoom']
        w, h = int(1080 / z) // 2 * 2, int(1920 / z) // 2 * 2
        vf += f',crop={w}:{h}:{int(cx * 1080 - w / 2)}:{int(cy * 1920 - h / 2)},scale=1080:1920'
    # aproximação discreta e contínua (sem "solavanco" no corte)
    zexpr = f'1.0+0.05*on/{max(n - 1, 1)}'
    vf += (f',fps={FPS},scale=1620:2880:flags=lanczos,'
           f"zoompan=z='{zexpr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps={FPS},"
           f'{GRADE},setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=1')
    run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', str(s['ss']), '-i', src(s['stamp']),
         '-vf', vf, '-an', '-frames:v', str(n), '-c:v', 'libx264', '-crf', '15', '-preset', 'medium',
         '-r', str(FPS), p])
    if s['vol'] > 0:
        s['wav'] = os.path.join(WORK, f's{i:02d}.wav')
        run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', str(s['ss']), '-i', src(s['stamp']), '-vn',
             '-af', f'aformat=channel_layouts=stereo,loudnorm=I=-18:TP=-2,aresample=44100,apad,'
                    f'atrim=0:{s["dur"]},afade=t=in:d=0.02,afade=t=out:st={s["dur"] - 0.06}:d=0.06',
             '-ac', '2', '-ar', '44100', '-t', f"{s['dur']:.4f}", s['wav']])
p = os.path.join(WORK, 's99.mp4')
black(p, fr(TITLE))
parts.append(p)
with open(os.path.join(WORK, 'lista.txt'), 'w') as fh:
    fh.writelines(f"file '{x}'\n" for x in parts)
run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', os.path.join(WORK, 'lista.txt'),
     '-c:v', 'libx264', '-crf', '15', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-an',
     '-frames:v', str(fr(TOTAL)), os.path.join(WORK, 'base.mp4')])
print('base.mp4 ok')

N = int(TOTAL * SR)
VL, VR = np.zeros(N), np.zeros(N)
for s in segs:
    if not s.get('wav'):
        continue
    _, a = wavfile.read(s['wav'])
    a = a.astype(float) / 32768 * s['vol']
    i0 = int(round(s['start'] * SR))
    n = min(len(a), int(round(s['dur'] * SR)), N - i0)
    VL[i0:i0 + n] += a[:n, 0]
    VR[i0:i0 + n] += a[:n, 1]
wavfile.write(os.path.join(WORK, 'falas.wav'), SR,
              (np.clip(np.stack([VL, VR], 1), -1, 1) * 32767).astype(np.int16))
print('falas.wav ok')

# ---------------- trilha de trailer ----------------
rng = np.random.default_rng(5)
DRY_L, DRY_R = np.zeros(N), np.zeros(N)
WET = np.zeros(N)


def put(sig, t0, gain=1.0, pan=0.0, rev=0.0):
    i = int(round(t0 * SR))
    if i >= N or i < 0:
        return
    sig = sig[:N - i] * gain
    DRY_L[i:i + len(sig)] += sig * np.sqrt((1 - pan) / 2) * 1.414
    DRY_R[i:i + len(sig)] += sig * np.sqrt((1 + pan) / 2) * 1.414
    WET[i:i + len(sig)] += sig * rev


def saws(freqs, d, cutoff, detune=0.12, n=5):
    t_ = tt(d)
    out = np.zeros(len(t_))
    for f in freqs:
        for k in range(n):
            ff = f * 2 ** ((k - (n - 1) / 2) * detune / 12)
            out += signal.sawtooth(2 * np.pi * ff * t_ + rng.uniform(0, 6.28))
    return lp(out / (len(freqs) * n), cutoff, 4)


def impact(d=3.0):
    t_ = tt(d)
    f = 30 + 70 * np.exp(-t_ * 18)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t_ * 1.6)
    crack = hp(rng.standard_normal(len(t_)), 1200) * np.exp(-t_ * 30) * 0.6
    body = lp(rng.standard_normal(len(t_)), 400) * np.exp(-t_ * 6) * 0.8
    return np.tanh((sub * 1.3 + crack + body) * 1.4)


def braam(d=3.0):
    out = saws([note(24), note(36), note(43), note(48)], d, 900, detune=0.3, n=6)
    e = np.minimum(1, tt(d) / 0.04) * np.exp(-tt(d) * 0.9)
    return np.tanh(out * 3.5) * e * 0.8


def riser(d, f0=200, f1=4000):
    t_ = tt(d)
    nz = rng.standard_normal(len(t_))
    out = np.zeros(len(t_))
    steps = 40
    for k in range(steps):
        a, b = int(k * len(t_) / steps), int((k + 1) * len(t_) / steps)
        fc = f0 * (f1 / f0) ** (k / steps)
        out[a:b] = bp(nz, fc * 0.8, min(fc * 1.25, SR / 2 - 100))[a:b]
    fsw = 110 * (8 ** (t_ / d))
    tone = signal.sawtooth(2 * np.pi * np.cumsum(fsw) / SR) * 0.25
    return (out * 2.2 + lp(tone, 3000)) * (t_ / d) ** 2.2


def tick(g=1.0):
    t_ = tt(0.05)
    return hp(rng.standard_normal(len(t_)), 5000) * np.exp(-t_ * 140) * 0.4 * g


def tom(f=70):
    t_ = tt(0.9)
    ff = f * (1 + 0.6 * np.exp(-t_ * 25))
    return (np.sin(2 * np.pi * np.cumsum(ff) / SR) * np.exp(-t_ * 5)
            + lp(rng.standard_normal(len(t_)), 900) * np.exp(-t_ * 20) * 0.4)


def whoosh_rev(d=0.6):
    t_ = tt(d)
    return bp(rng.standard_normal(len(t_)), 1500, 8000) * (t_ / d) ** 3 * 0.8


def piano(f, d=2.5):
    t_ = tt(d)
    x = sum(np.sin(2 * np.pi * f * h * t_) * a * np.exp(-t_ * (1.5 + h)) for h, a in ((1, 1), (2, 0.5), (3, 0.25), (4, 0.12)))
    return x * np.minimum(1, t_ / 0.004) * 0.5


PROG = [(36, (48, 51, 55)), (32, (44, 48, 51)), (39, (51, 55, 58)), (34, (46, 50, 53))]  # Cm Ab Eb Bb


def block(a, b, level):
    """Pulso de trailer entre a e b; level 1..3 acrescenta camadas."""
    bar = 4 * BEAT
    k = 0
    while a + k * bar < b - 1e-6:
        tb = a + k * bar
        root, chord = PROG[k % 4]
        ln = min(bar, b - tb)
        pad = saws([note(x) for x in chord], ln + 0.3, 1400 + 500 * level, detune=0.15, n=4)
        put(pad * env(ln + 0.3, 0.12, 0.3), tb, 0.18 + 0.05 * level, rev=0.5)
        for j in range(int(round(ln / (BEAT / 4)))):
            ts = tb + j * BEAT / 4
            pul = saws([note(root)], BEAT / 4, 600 + 200 * level, n=2) * np.exp(-tt(BEAT / 4) * 18)
            put(pul, ts, 0.5 if j % 4 == 0 else 0.32)
            if level >= 2:
                put(tick(0.5 if j % 2 else 0.9), ts, 0.45, pan=0.25)
            if level >= 3 and j % 2 == 1:
                put(saws([note(root + 12)], BEAT / 4, 2500, n=2) * np.exp(-tt(BEAT / 4) * 22), ts, 0.18, pan=-0.3)
        for j in range(int(round(ln / BEAT))):
            put(tom(60), tb + j * BEAT, 0.75 if j % 2 == 0 else 0.0, rev=0.35)
            if level >= 2 and j % 2 == 1:
                put(tom(95), tb + j * BEAT, 0.5, pan=-0.2, rev=0.35)
        k += 1


clips = [s for s in segs if s['kind'] == 'clip']
cards = [s for s in segs if s['kind'] == 'card']
KAR = next(s for s in segs if s['kind'] == 'karaoke')
SEL = next(s for s in segs if s['kind'] == 'selfie')

# abertura: drone, notas de piano esparsas e riser
dr = saws([note(36), note(43)], INTRO + 0.4, 280, detune=0.2, n=6) * np.minimum(1, tt(INTRO + 0.4) / 1.0)
put(dr, 0, 0.5, rev=0.3)
for tk, n_ in ((0.3, 72), (1.3, 67), (2.1, 75)):
    put(piano(note(n_)), tk, 0.5, pan=0.15, rev=0.9)
put(riser(1.6), INTRO - 1.6, 0.35, rev=0.4)
put(whoosh_rev(0.5), INTRO - 0.5, 0.6)

# blocos de momentos, cada um mais intenso
edges = [INTRO] + [c['start'] for c in cards]
for lvl, (a, b) in enumerate(zip(edges, [c['start'] for c in cards]), 1):
    start = a if lvl == 1 else a + 1.0  # após cada cartela
    put(impact(2.5), start, 0.9, rev=0.5)
    if lvl == 1:
        put(braam(2.5), start, 0.6, rev=0.5)
    block(start, b, lvl)
    put(riser(0.9), b - 0.9, 0.25, rev=0.3)
    put(whoosh_rev(0.35), b - 0.35, 0.5)

# cartelas: golpe seco, braam e silêncio com cauda de reverberação
for c in cards:
    put(impact(2.0), c['start'], 1.0, rev=0.7)
    put(braam(1.6), c['start'], 0.55, rev=0.8)
    put(piano(note(60), 2.0), c['start'] + 0.05, 0.6, rev=1.0)

# bordão: tensão por baixo da voz
K = KAR['start']
put(saws([note(36), note(43), note(48)], KAR['dur'], 500, n=5) * env(KAR['dur'], 0.4, 0.2), K, 0.26, rev=0.5)
put(riser(KAR['dur'] - 0.2, 150, 6000), K, 0.3, rev=0.4)
tk = K
while tk < K + KAR['dur'] - 0.25:
    u = (tk - K) / KAR['dur']
    put(tick(0.5 + 0.6 * u), tk, 0.8, pan=0.2)
    tk += BEAT / (1 + 3 * u)
LHIT = SEL['start'] - 0.2
put(impact(3.0), LHIT, 1.0, rev=0.6)
put(braam(2.0), LHIT, 0.5, rev=0.5)
put(applause(SEL['dur'] + 1.2) * env(SEL['dur'] + 1.2, 0.1, 1.0), SEL['start'], 0.3, rev=0.2)

# cartela final
T = TITLE_AT
put(whoosh_rev(0.5), T - 0.5, 0.6)
put(impact(3.5), T, 1.0, rev=0.7)
put(braam(3.5), T, 0.8, rev=0.7)
fin = saws([note(x) for x in (36, 48, 51, 55, 60, 67)], TITLE, 2200, detune=0.12, n=5) * env(TITLE, 0.4, 1.4)
put(fin, T + 0.2, 0.33, rev=0.8)
for k, n_ in enumerate((72, 79, 84)):
    put(piano(note(n_), 3.0), T + 0.9 + k * 0.2, 0.55, pan=(-0.3, 0, 0.3)[k], rev=0.9)

# reverberação por convolução
ir_t = tt(2.8)
irL = lp(rng.standard_normal(len(ir_t)) * np.exp(-ir_t * 2.4), 5000)
irR = lp(rng.standard_normal(len(ir_t)) * np.exp(-ir_t * 2.4), 5000)
wetL = signal.fftconvolve(WET, irL)[:N] * 0.08
wetR = signal.fftconvolve(WET, irR)[:N] * 0.08
mix = np.stack([DRY_L + wetL, DRY_R + wetR], 1)
mix = signal.sosfilt(signal.butter(2, 25, 'highpass', fs=SR, output='sos'), mix, axis=0)
fo = int(0.7 * SR)
mix[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
mix = np.tanh(mix / (np.max(np.abs(mix)) + 1e-9) * 1.3) / np.tanh(1.3) * 0.9
wavfile.write(os.path.join(WORK, 'musica.wav'), SR, (mix * 32767).astype(np.int16))
print('musica.wav ok')

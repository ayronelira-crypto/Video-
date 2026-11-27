"""Abertura cinematográfica do SENSACIONAL GLEIDSTON SHOW (30 s, 9:16).

Conceito: tratamento de série de prestígio (preto e dourado, granulação,
correção de cor, legendas de documentário) aplicado aos momentos mais
improváveis do Gleidston. O humor nasce do contraste.

Gera em build_pro/:
  base.mp4   vídeo dos trechos, com correção de cor e aproximação suave
  falas.wav  áudio original dos trechos, posicionado amostra a amostra
  musica.wav trilha no estilo trailer (drone, pulso, riser, impactos)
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
BEAT = 0.5  # 120 BPM: todos os cortes caem no tempo


def fr(x):
    return int(round(x * FPS))


def src(stamp):
    m = [p for p in glob.glob(os.path.join(SRC, '*.mp4')) if stamp in os.path.basename(p)]
    if not m:
        sys.exit(f'vídeo não encontrado: {stamp}')
    return m[0]


MESES = ['JAN', 'FEV', 'MAR', 'ABR', 'MAI', 'JUN', 'JUL', 'AGO', 'SET', 'OUT', 'NOV', 'DEZ']


def data(stamp):
    y, m, d = stamp[:4], int(stamp[4:6]), stamp[6:8]
    return f'{d} {MESES[m - 1]} {y}'


INTRO = 3.5
# (arquivo, início, duração, epíteto, zoom)
MOMENTOS = [
    ('20230930_230831', 0.0, 1.5, 'A CRISE', None),
    ('20260221_210520', 0.6, 1.5, 'O GALÃ', None),
    ('20260912_234213', 8.0, 1.5, 'O EXECUTIVO', None),
    ('20250405_035408', 2.4, 2.0, 'O ATLETA', (0.5, 0.52, 1.6)),
    ('20250405_035214', 7.4, 1.5, 'O ESTRATEGISTA', None),
    ('20261121_222340', 4.2, 1.5, 'O VIAJANTE', None),
    ('20251129_213802', 2.0, 1.5, 'O DANÇARINO', None),
    ('20260101_020345', 1.0, 1.5, 'O ÍDOLO', None),
    ('20250419_011504', 4.6, 1.5, 'O INCANSÁVEL', None),
    ('20260801_013651', 5.5, 1.5, 'O SOBREVIVENTE', None),
    ('20260221_210520', 10.4, 1.5, 'O IMPREVISÍVEL', None),
]
KARAOKE = ('20260731_214732', 8.6, 4.5)
SELFIE = ('20250823_222125', 3.6, 1.5)
TITLE = 3.5

segs = []
t = INTRO
for i, (stamp, ss, d, ep, zoom) in enumerate(MOMENTOS, 1):
    segs.append(dict(kind='clip', stamp=stamp, ss=ss, start=t, dur=d, frames=fr(d),
                     title=ep, num=f'{i:02d}', date=data(stamp), zoom=zoom, vol=0.32))
    t += d
for kind, (stamp, ss, d), vol in (('karaoke', KARAOKE, 1.0), ('selfie', SELFIE, 0.9)):
    segs.append(dict(kind=kind, stamp=stamp, ss=ss, start=t, dur=d, frames=fr(d),
                     date=data(stamp), zoom=None, vol=vol, title='A LENDA' if kind == 'selfie' else ''))
    t += d
TITLE_AT = t
TOTAL = t + TITLE
assert abs(TOTAL - 30.0) < 1e-6, TOTAL
with open(os.path.join(HERE, 'pro_timeline.js'), 'w') as fh:
    fh.write('window.TIMELINE = ' + json.dumps(dict(intro=INTRO, title=TITLE_AT, total=TOTAL, segs=segs),
                                              ensure_ascii=False, indent=1) + ';\n')
print(f'duração: {TOTAL:.1f} s, título em {TITLE_AT:.1f} s')


# ---------------- vídeo ----------------
def run(cmd):
    subprocess.run(cmd, check=True)


GRADE = ('eq=contrast=1.14:saturation=0.82:gamma=0.96,'
         'colorbalance=rs=-0.04:bs=0.05:rm=0.02:bm=-0.01:rh=0.06:gh=0.02:bh=-0.05')


def black(path, frames):
    run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', f'color=black:s=1080x1920:r={FPS}',
         '-frames:v', str(frames), '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', path])


parts = [os.path.join(WORK, 's00.mp4')]
black(parts[0], fr(INTRO))
for i, s in enumerate(segs, 1):
    n = s['frames']
    vf = 'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920'
    if s['zoom']:
        cx, cy, z = s['zoom']
        w, h = int(1080 / z) // 2 * 2, int(1920 / z) // 2 * 2
        vf += f',crop={w}:{h}:{int(cx * 1080 - w / 2)}:{int(cy * 1920 - h / 2)},scale=1080:1920'
    # aproximação: pequeno "soco" de 1,10x no corte e depois avanço lento
    zexpr = f"if(lt(on,6),1.10-0.10*on/6,1.0+0.045*(on-6)/{max(n - 6, 1)})"
    vf += (f',fps={FPS},scale=1620:2880:flags=lanczos,'
           f"zoompan=z='{zexpr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps={FPS},"
           f'{GRADE},setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=1')
    p = os.path.join(WORK, f's{i:02d}.mp4')
    run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', str(s['ss']), '-i', src(s['stamp']),
         '-vf', vf, '-an', '-frames:v', str(n), '-c:v', 'libx264', '-crf', '15', '-preset', 'medium',
         '-r', str(FPS), p])
    parts.append(p)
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
    _, a = wavfile.read(s['wav'])
    a = a.astype(float) / 32768 * s['vol']
    i0 = int(round(s['start'] * SR))
    n = min(len(a), int(round(s['dur'] * SR)), N - i0)
    VL[i0:i0 + n] += a[:n, 0]
    VR[i0:i0 + n] += a[:n, 1]
wavfile.write(os.path.join(WORK, 'falas.wav'), SR,
              (np.clip(np.stack([VL, VR], 1), -1, 1) * 32767).astype(np.int16))
print('falas.wav ok')

# ---------------- trilha estilo trailer ----------------
rng = np.random.default_rng(5)
DRY_L, DRY_R = np.zeros(N), np.zeros(N)   # sinal seco
WET = np.zeros(N)                          # envio para a reverberação


def put(sig, t0, gain=1.0, pan=0.0, rev=0.0):
    i = int(round(t0 * SR))
    if i >= N or i < 0:
        return
    sig = sig[:N - i] * gain
    DRY_L[i:i + len(sig)] += sig * np.sqrt((1 - pan) / 2) * 1.414
    DRY_R[i:i + len(sig)] += sig * np.sqrt((1 + pan) / 2) * 1.414
    WET[i:i + len(sig)] += sig * rev


def saws(freqs, d, cutoff, detune=0.12, n=5):
    tt_ = tt(d)
    out = np.zeros(len(tt_))
    for f in freqs:
        for k in range(n):
            ff = f * 2 ** ((k - (n - 1) / 2) * detune / 12)
            out += signal.sawtooth(2 * np.pi * ff * tt_ + rng.uniform(0, 6.28))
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
    n = rng.standard_normal(len(t_))
    out = np.zeros(len(t_))
    steps = 40
    for k in range(steps):
        a, b = int(k * len(t_) / steps), int((k + 1) * len(t_) / steps)
        fc = f0 * (f1 / f0) ** (k / steps)
        out[a:b] = bp(n, fc * 0.8, min(fc * 1.25, SR / 2 - 100))[a:b]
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


CLIP0 = segs[0]['start']
KAR = next(s for s in segs if s['kind'] == 'karaoke')
SEL = next(s for s in segs if s['kind'] == 'selfie')

# 0 – 3,5 s: drone que abre + riser
dr = saws([note(36), note(43)], INTRO + 0.5, 300, detune=0.2, n=6)
dr *= np.minimum(1, tt(INTRO + 0.5) / 1.2)
put(dr, 0, 0.55, rev=0.3)
put(saws([note(24)], INTRO, 120, n=3) * np.minimum(1, tt(INTRO) / 2), 0, 0.6)
put(riser(2.0), INTRO - 2.0, 0.35, rev=0.4)
put(whoosh_rev(0.6), INTRO - 0.6, 0.6)
for k in range(int(INTRO / BEAT)):
    put(tick(0.6 + 0.4 * k / 7), k * BEAT + 0.02, 0.8, pan=0.3, rev=0.2)

# impacto de entrada
put(impact(3.0), CLIP0, 1.0, rev=0.5)
put(braam(3.0), CLIP0, 0.7, rev=0.5)

# montagem: pulso em semicolcheias, toms e acordes graves (Dó menor)
PROG = [(36, (48, 51, 55)), (32, (44, 48, 51)), (39, (51, 55, 58)), (34, (46, 50, 53))]  # Cm Ab Eb Bb
mt0, mt1 = CLIP0, KAR['start']
bar = 4 * BEAT
b = 0
while mt0 + b * bar < mt1 - 1e-6:
    tb = mt0 + b * bar
    root, chord = PROG[b % 4]
    ln = min(bar, mt1 - tb)
    pad = saws([note(x) for x in chord], ln + 0.4, 1600, detune=0.15, n=4)
    pad *= env(ln + 0.4, 0.15, 0.4)
    put(pad, tb, 0.25, rev=0.5)
    for k in range(int(round(ln / (BEAT / 4)))):
        ts = tb + k * BEAT / 4
        tt_ = tt(BEAT / 4)
        pul = saws([note(root)], BEAT / 4, 700, n=2) * np.exp(-tt_ * 18)
        put(pul, ts, 0.55 if k % 4 == 0 else 0.35)
        put(tick(0.5 if k % 2 else 0.9), ts, 0.5, pan=0.25)
    for k in range(int(round(ln / BEAT))):
        if k % 2 == 0:
            put(tom(60), tb + k * BEAT, 0.8, rev=0.35)
        else:
            put(tom(95), tb + k * BEAT, 0.45, pan=-0.2, rev=0.35)
    b += 1
# acento em cada corte
for s in segs[1:]:
    if s['kind'] != 'clip':
        break
    put(whoosh_rev(0.3), s['start'] - 0.3, 0.35)
    put(impact(1.2) * 0.5, s['start'], 0.5, rev=0.3)
# subida para o bordão
put(riser(2.0), KAR['start'] - 2.0, 0.3, rev=0.4)

# bordão: só tensão por baixo da voz dele
K = KAR['start']
put(impact(2.0), K, 0.6, rev=0.6)
put(saws([note(36), note(43), note(48)], KAR['dur'], 500, n=5) * env(KAR['dur'], 0.3, 0.2), K, 0.3, rev=0.5)
put(riser(KAR['dur'] - 0.2, 150, 6000), K, 0.35, rev=0.4)
tk = K
while tk < K + KAR['dur'] - 0.05:
    u = (tk - K) / KAR['dur']
    put(tick(0.6 + 0.6 * u), tk, 0.9, pan=0.2)
    tk += BEAT / (1 + 3 * u)

# "L" + gargalhada
LHIT = SEL['start'] - 0.2   # o "L" final cai 0,2 s antes do corte para a gargalhada
put(impact(3.0), LHIT, 1.0, rev=0.6)
put(braam(2.0), LHIT, 0.5, rev=0.5)
put(applause(SEL['dur'] + 1.5) * env(SEL['dur'] + 1.5, 0.1, 1.2), SEL['start'], 0.35, rev=0.2)

# cartela final
T = TITLE_AT
put(whoosh_rev(0.5), T - 0.5, 0.6)
put(impact(3.5), T, 1.0, rev=0.7)
put(braam(3.5), T, 0.8, rev=0.7)
fin = saws([note(x) for x in (36, 48, 51, 55, 60, 67)], TITLE, 2200, detune=0.12, n=5)
fin *= env(TITLE, 0.4, 1.2)
put(fin, T + 0.2, 0.35, rev=0.8)
bell_t = tt(3.0)
for k, n_ in enumerate((72, 79, 84)):
    bell = sum(np.sin(2 * np.pi * note(n_) * h * bell_t) * a for h, a in ((1, 1), (2.76, 0.4), (5.4, 0.2)))
    put(bell * np.exp(-bell_t * 2.2) * 0.2, T + 0.9 + k * 0.18, 1.0, pan=(-0.3, 0, 0.3)[k], rev=0.8)

# reverberação por convolução (resposta ao impulso sintética de 2,8 s)
ir_t = tt(2.8)
irL = rng.standard_normal(len(ir_t)) * np.exp(-ir_t * 2.4)
irR = rng.standard_normal(len(ir_t)) * np.exp(-ir_t * 2.4)
irL, irR = lp(irL, 5000), lp(irR, 5000)
wetL = signal.fftconvolve(WET, irL)[:N] * 0.08
wetR = signal.fftconvolve(WET, irR)[:N] * 0.08
mix = np.stack([DRY_L + wetL, DRY_R + wetR], 1)
mix = signal.sosfilt(signal.butter(2, 25, 'highpass', fs=SR, output='sos'), mix, axis=0)
fo = int(0.6 * SR)
mix[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
mix = np.tanh(mix / (np.max(np.abs(mix)) + 1e-9) * 1.3) / np.tanh(1.3) * 0.9
wavfile.write(os.path.join(WORK, 'musica.wav'), SR, (mix * 32767).astype(np.int16))
print('musica.wav ok')

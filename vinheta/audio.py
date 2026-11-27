"""Trilha sintetizada da vinheta (18 s, 44,1 kHz, estéreo).

Tudo é gerado por síntese: rufar de caixa, prato, fanfarra de metais,
batida de auditório, aplausos, assobios e um "AAAAAA" vocal (formantes).
Os tempos batem com os de index.html.
"""
import sys
import numpy as np
from scipy import signal
from scipy.io import wavfile
from synth import *

DUR = 18.0
add, L, R, N = mixer(DUR)

# =================== montagem ===================
# 0.3–2.0: digitação de "SENHORAS / E SENHORES..." + tapete de suspense
for k in range(8):
    add(tick(), 0.3 + k * (0.7 / 8), pan=-0.2)
for k in range(13):
    add(tick(), 1.05 + k * (0.95 / 13), pan=0.2)
pad_t = tt(2.6)
pad = sum(np.sin(2 * np.pi * note(n) * pad_t) for n in (45, 52, 57, 60))
add(lp(pad, 800) * env(2.6, 0.6, 0.4) * 0.07, 0.0)

# 2.5: "COM VOCÊS..."
add(whoosh(0.35, up=True), 2.2, 0.8)
add(boing(150, 0.6), 2.5, 0.9)
add(kick(), 2.5, 0.8)

# 2.6–4.0: rufar de caixa em crescendo
t = 2.6
while t < 3.98:
    k = (t - 2.6) / 1.4
    add(snare(0.25 + 0.75 * k ** 1.5), t, pan=rng.uniform(-0.3, 0.3))
    t += 1 / (14 + 14 * k)

# 4.0: prato + fanfarra + aplausos
add(crash(3.0), 4.0, 1.0)
add(kick(), 4.0, 1.2)
add(brass([note(67)], 0.11, 0.6), 4.0)
add(brass([note(67)], 0.11, 0.6), 4.12)
add(brass([note(67)], 0.11, 0.6), 4.24)
add(brass([note(60), note(64), note(67), note(72)], 0.75, 0.75), 4.36)
add(boing(220, 0.5), 4.62, 0.7)              # GLEIDSTON assenta
add(kick(), 4.62, 1.0)
add(brass([note(65), note(69), note(72)], 0.22, 0.6), 4.95)
add(brass([note(67), note(71), note(74)], 0.22, 0.6), 5.2)
add(boing(300, 0.45), 5.2, 0.6)               # selo SHOW
add(crash(1.5), 5.45, 0.5)
add(brass([note(60), note(64), note(67), note(72), note(76)], 0.6, 0.8), 5.45)
add(applause(6.8) * env(6.8, 0.3, 1.5), 4.05, 1.0)
for w in (4.4, 5.0, 6.3, 7.9, 9.2):
    whistle(add, w, rng.uniform(1500, 2100))

# 5.8–10.5: batida de auditório, 128 BPM
bpm = 128
beat = 60 / bpm
start = 5.95
bass_line = [36, 36, 43, 43, 41, 41, 43, 47]  # C C G G F F G B
stabs = [(60, 64, 67), (60, 64, 67), (59, 62, 67), (59, 62, 67),
         (60, 65, 69), (60, 65, 69), (62, 67, 71), (62, 65, 71)]
b = 0
while start + b * beat < 10.45:
    tb = start + b * beat
    add(kick(), tb, 0.9)
    if b % 2 == 1:
        add(clap(), tb, 0.8)
    add(hat(), tb + beat / 2, 0.8, pan=0.3)
    bar_i = (b // 2) % len(bass_line)
    add(bass(note(bass_line[bar_i]), beat * 0.45), tb)
    add(bass(note(bass_line[bar_i] + 12), beat * 0.3), tb + beat / 2, 0.7)
    if b % 2 == 1:
        add(brass([note(n) for n in stabs[bar_i]], beat * 0.3, 0.45, 3500), tb + beat / 2)
    b += 1
# frase de metais por cima
mel = [(72, 0.5), (74, 0.5), (76, 1.0), (79, 1.0), (76, 0.5), (74, 0.5), (72, 2.0),
       (74, 0.5), (76, 0.5), (77, 1.0), (79, 1.0), (81, 1.0), (79, 2.0)]
tm = start + 2 * beat
for n, ln in mel:
    if tm + ln * beat > 10.45:
        break
    add(brass([note(n)], ln * beat * 0.9, 0.35, 3000), tm, pan=-0.15)
    tm += ln * beat

# 10.5: virada para o bordão
add(whoosh(0.45, up=True), 10.1, 1.0)
add(crash(1.2), 10.5, 0.6)
add(kick(), 10.6, 1.1)
add(boing(170, 0.5), 10.6, 0.8)                # SOU
add(kick(), 11.0, 1.1)
add(brass([note(60), note(67), note(72)], 0.3, 0.6), 11.0)  # SENSACION
add(boing(240, 0.4), 11.0, 0.5)

# 11.4–14.0: "AAAAAAAA" subindo + rufar + plateia crescendo
add(vowel_aaa(2.6, 196, 523), 11.4, 2.2, pan=0.0)
add(vowel_aaa(2.6, 196 * 1.5, 523 * 1.5) * 0.7, 11.4)  # quinta acima, mais "cantado"
t = 11.4
while t < 13.98:
    k = (t - 11.4) / 2.6
    add(snare(0.15 + 0.6 * k ** 1.5), t, pan=rng.uniform(-0.3, 0.3))
    t += 1 / (12 + 16 * k)
for k in range(9):  # um "pop" a cada A que surge
    add(tick() * 1.5, 11.4 + k * (2.45 / 9))
crowd = applause(2.6, 120) * np.linspace(0, 1, int(2.6 * SR)) ** 2
add(crowd, 11.4, 0.7)

# 14.0: "L!" — pancada
add(crash(3.0), 14.0, 1.2)
add(kick(), 14.0, 1.5)
add(brass([note(48), note(60), note(64), note(67), note(72)], 1.2, 1.0, 3200), 14.0)
add(boing(120, 0.7), 14.02, 0.9)
add(applause(4.0) * env(4.0, 0.05, 1.5), 14.0, 1.2)
for w in (14.2, 14.6, 15.1):
    whistle(add, w, rng.uniform(1600, 2200))

# 15.5: assinatura final
add(whoosh(0.4, up=False), 15.15, 0.6)
add(kick(), 15.55, 1.2)
arp = [67, 72, 76, 79]
for k, n in enumerate(arp):
    add(brass([note(n)], 0.16, 0.6), 15.55 + k * 0.13)
add(brass([note(n) for n in (48, 60, 64, 67, 72, 76)], 1.9, 0.9, 3000), 16.1)
add(crash(2.0), 16.1, 0.8)
add(kick(), 16.1, 1.3)
add(applause(1.9) * env(1.9, 0.05, 1.2), 16.1, 0.8)

# ---------- master ----------
mix = np.stack([L, R], axis=1)
mix = signal.sosfilt(signal.butter(1, 30, 'highpass', fs=SR, output='sos'), mix, axis=0)
fade = np.ones(N)
fo = int(0.35 * SR)
fade[-fo:] = np.linspace(1, 0, fo)
mix *= fade[:, None]
mix = np.tanh(mix / np.max(np.abs(mix)) * 1.6) / np.tanh(1.6) * 0.92  # leve saturação/limitador
out = sys.argv[1] if len(sys.argv) > 1 else 'trilha.wav'
wavfile.write(out, SR, (mix * 32767).astype(np.int16))
print('ok', out)

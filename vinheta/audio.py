"""Trilha sintetizada da vinheta (18 s, 44,1 kHz, estéreo).

Tudo é gerado por síntese: rufar de caixa, prato, fanfarra de metais,
batida de auditório, aplausos, assobios e um "AAAAAA" vocal (formantes).
Os tempos batem com os de index.html.
"""
import numpy as np
from scipy import signal
from scipy.io import wavfile
import sys

SR = 44100
DUR = 18.0
N = int(SR * DUR)
L = np.zeros(N)
R = np.zeros(N)
rng = np.random.default_rng(7)


def add(sig, t0, gain=1.0, pan=0.0):
    i = int(t0 * SR)
    if i >= N:
        return
    sig = sig[: N - i]
    L[i:i + len(sig)] += sig * gain * np.sqrt((1 - pan) / 2) * 1.414
    R[i:i + len(sig)] += sig * gain * np.sqrt((1 + pan) / 2) * 1.414


def tt(d):
    return np.arange(int(d * SR)) / SR


def env(d, a=0.005, r=0.1, sustain=1.0):
    t = tt(d)
    e = np.minimum(1, t / max(a, 1e-4)) * sustain
    rel = np.clip((d - t) / max(r, 1e-4), 0, 1)
    return e * rel


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], 'bandpass', fs=SR, output='sos')
    return signal.sosfilt(sos, x)


def hp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, 'highpass', fs=SR, output='sos'), x)


def lp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, 'lowpass', fs=SR, output='sos'), x)


def note(n):  # MIDI -> Hz
    return 440 * 2 ** ((n - 69) / 12)


# ---------- instrumentos ----------
def snare(g=1.0):
    d = 0.18
    t = tt(d)
    n = hp(rng.standard_normal(len(t)), 1500) * np.exp(-t * 28)
    b = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 40)
    return (n * 0.7 + b * 0.5) * g


def kick():
    t = tt(0.45)
    f = 45 + 110 * np.exp(-t * 30)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 7) * 1.1


def clap():
    t = tt(0.25)
    n = bp(rng.standard_normal(len(t)), 900, 3500)
    e = np.exp(-t * 25)
    for k in (0.0, 0.011, 0.022):
        e += (t >= k) * np.exp(-np.maximum(t - k, 0) * 120) * 0.8
    return n * e * 0.6


def hat():
    t = tt(0.06)
    return hp(rng.standard_normal(len(t)), 7000) * np.exp(-t * 80) * 0.35


def crash(d=2.5):
    t = tt(d)
    n = hp(rng.standard_normal(len(t)), 3000)
    return n * np.exp(-t * 2.2) * 0.6


def brass(freqs, d, g=0.25, bright=2500):
    t = tt(d)
    out = np.zeros(len(t))
    for f in freqs:
        for det in (-0.25, 0.0, 0.25):  # coro leve
            ff = f * 2 ** (det / 100 * 8)
            vib = 1 + 0.004 * np.sin(2 * np.pi * 5.5 * t) * np.clip(t * 3, 0, 1)
            ph = 2 * np.pi * np.cumsum(ff * vib) / SR
            out += signal.sawtooth(ph) / 3
    # "abertura" do metal: filtro que abre no ataque
    e = env(d, a=0.02, r=0.12)
    out = lp(out, bright) * e
    return out * g / max(1, len(freqs) ** 0.5)


def bass(f, d):
    t = tt(d)
    s = signal.square(2 * np.pi * f * t) * 0.3 + np.sin(2 * np.pi * f * t) * 0.7
    return lp(s, 900) * env(d, 0.005, 0.05) * 0.45


def boing(f0=180, d=0.5):
    t = tt(d)
    f = f0 * (1 + 0.6 * np.sin(2 * np.pi * 14 * t) * np.exp(-t * 5)) * (1 + t * 1.5)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6) * 0.4


def whoosh(d=0.5, up=True):
    t = tt(d)
    n = rng.standard_normal(len(t))
    out = np.zeros(len(t))
    steps = 20
    for k in range(steps):
        a, b = int(k * len(t) / steps), int((k + 1) * len(t) / steps)
        x = k / steps if up else 1 - k / steps
        fc = 400 + 5000 * x
        out[a:b] = bp(n, fc * 0.7, fc * 1.3)[a:b]
    return out * np.sin(np.pi * t / d) * 0.5


def tick():
    t = tt(0.03)
    return bp(rng.standard_normal(len(t)), 2000, 6000) * np.exp(-t * 200) * 0.4


def applause(d, density=180):
    out = np.zeros(int(d * SR))
    c = clap_small = None
    n_claps = int(d * density)
    for _ in range(n_claps):
        i = rng.integers(0, len(out) - 2000)
        ln = 1500
        tc = np.arange(ln) / SR
        burst = rng.standard_normal(ln) * np.exp(-tc * rng.uniform(150, 300))
        out[i:i + ln] += burst * rng.uniform(0.3, 1.0)
    out = bp(out, 700, 6000)
    return out / (np.max(np.abs(out)) + 1e-9) * 0.35


def whistle(t0, f0=1800):
    d = 0.7
    t = tt(d)
    f = f0 + 900 * np.sin(np.pi * t / d) - 300 * t
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(d, 0.05, 0.15) * 0.12
    add(s, t0, pan=rng.uniform(-0.7, 0.7))


def vowel_aaa(d, f0a, f0b):
    """Um 'AAAAAAA' cantado: pulso glotal + formantes da vogal /a/."""
    t = tt(d)
    f0 = f0a * (f0b / f0a) ** (t / d)
    vib = 1 + 0.025 * np.sin(2 * np.pi * 6.2 * t) * np.clip(t, 0, 1)
    ph = 2 * np.pi * np.cumsum(f0 * vib) / SR
    src = signal.sawtooth(ph) + 0.15 * rng.standard_normal(len(t))
    v = np.zeros(len(t))
    for fc, bw, g in ((800, 120, 1.0), (1200, 140, 0.6), (2600, 220, 0.25), (3300, 300, 0.12)):
        v += bp(src, fc - bw, fc + bw) * g
    return v * env(d, 0.08, 0.05) * 0.7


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
add(boing(220, 0.5), 4.62, 0.7)              # GLADSTONE assenta
add(kick(), 4.62, 1.0)
add(brass([note(65), note(69), note(72)], 0.22, 0.6), 4.95)
add(brass([note(67), note(71), note(74)], 0.22, 0.6), 5.2)
add(boing(300, 0.45), 5.2, 0.6)               # selo SHOW
add(crash(1.5), 5.45, 0.5)
add(brass([note(60), note(64), note(67), note(72), note(76)], 0.6, 0.8), 5.45)
add(applause(6.8) * env(6.8, 0.3, 1.5), 4.05, 1.0)
for w in (4.4, 5.0, 6.3, 7.9, 9.2):
    whistle(w, rng.uniform(1500, 2100))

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
    whistle(w, rng.uniform(1600, 2200))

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

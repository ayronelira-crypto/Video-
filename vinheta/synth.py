"""Instrumentos sintetizados usados pelas trilhas (44,1 kHz).

Tudo é gerado por síntese: rufar de caixa, prato, fanfarra de metais,
batida de auditório, aplausos, assobios e um "AAAAAA" vocal (formantes).
Os tempos batem com os de index.html.
"""
import numpy as np
from scipy import signal
from scipy.io import wavfile
import sys

SR = 44100
rng = np.random.default_rng(7)


def mixer(dur):
    """Cria buffers estéreo e devolve (add, L, R, N)."""
    N = int(SR * dur)
    L = np.zeros(N)
    R = np.zeros(N)

    def add(sig, t0, gain=1.0, pan=0.0):
        i = int(t0 * SR)
        if i >= N or i < 0:
            return
        sig = sig[: N - i]
        L[i:i + len(sig)] += sig * gain * np.sqrt((1 - pan) / 2) * 1.414
        R[i:i + len(sig)] += sig * gain * np.sqrt((1 + pan) / 2) * 1.414
    return add, L, R, N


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


def whistle(add, t0, f0=1800):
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



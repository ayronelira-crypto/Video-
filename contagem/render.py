"""Contagem regressiva JD RUN b-day (1152 x 192).

10 a 01, um número por segundo, e depois LARGADAAAA! por 60 segundos
com variações de animação. Gera quadros PNG em build/ e o áudio em build/audio.wav.
"""
import math
import os
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
W, H = 1152, 192
FPS = 30
COUNT_S = 10
LARGADA_S = 60
TOTAL = (COUNT_S + LARGADA_S) * FPS

BG_LIGHT = np.array([251, 180, 212], np.float32)
BG_STRIPE = np.array([255, 168, 207], np.float32)
HOT = (253, 42, 101)
WHITE = (255, 255, 255)

ANTON = os.path.join(HERE, "fonts", "Anton.ttf")

SHEAR = 0.18  # inclinação itálica como no "RUN" do logotipo

_font_cache = {}


def font(path, size):
    key = (path, int(size))
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(path, int(size))
    return _font_cache[key]


# ---------------------------------------------------------------- fundo
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def background(t, tint=0.0):
    v = np.sin(
        yy * 0.050
        + 2.4 * np.sin(xx * 0.0052 + t * 0.55)
        + 1.2 * np.sin(xx * 0.0125 - yy * 0.018 - t * 0.8)
        + t * 0.9
    )
    m = np.clip(v * 3.0 + 0.5, 0, 1)[..., None]
    img = BG_LIGHT * (1 - m) + BG_STRIPE * m
    if tint > 0:
        img = img * (1 - tint) + np.array(HOT, np.float32) * tint
    return Image.fromarray(img.astype(np.uint8), "RGB").convert("RGBA")


# ---------------------------------------------------------------- logotipo
def load_logo():
    src = np.array(Image.open(os.path.join(HERE, "identidade.png")).convert("RGB")).astype(np.int32)
    crop = src[690:1030, 190:1360]
    r, g, b = crop[..., 0], crop[..., 1], crop[..., 2]
    # rosa forte: G baixo; branco: tudo alto. Fundo rosa claro tem G ~ 170.
    a_hot = np.clip((150 - g) / 60.0, 0, 1)
    a_white = np.clip((np.minimum(np.minimum(r, g), b) - 205) / 40.0, 0, 1)
    alpha = np.maximum(a_hot, a_white)
    rgb = np.where(a_white[..., None] > a_hot[..., None], 255, np.array(HOT)).astype(np.uint8)
    rgba = np.dstack([rgb, (alpha * 255).astype(np.uint8)])
    img = Image.fromarray(rgba, "RGBA")
    return img.crop(img.getbbox())


LOGO = None


def logo_scaled(h):
    w = int(LOGO.width * h / LOGO.height)
    return LOGO.resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------- texto
def text_layer(txt, size, fill=WHITE, stroke=0, stroke_fill=HOT, path=ANTON, shear=SHEAR):
    f = font(path, size)
    l, t, r, b = f.getbbox(txt, stroke_width=stroke)
    pad = int(size * 0.35) + stroke
    w, h = r - l + pad * 2, b - t + pad * 2
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.text((pad - l, pad - t), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    if shear:
        extra = int(h * shear)
        lay = lay.transform(
            (w + extra, h), Image.AFFINE, (1, shear, -extra, 0, 1, 0), resample=Image.BICUBIC
        )
    return lay.crop(lay.getbbox()) if lay.getbbox() else lay


def fit_size(txt, max_w, max_h, path=ANTON, stroke=0):
    lo, hi = 8, 400
    while lo < hi:
        mid = (lo + hi + 1) // 2
        lay = text_layer(txt, mid, path=path, stroke=stroke)
        if lay.width <= max_w and lay.height <= max_h:
            lo = mid
        else:
            hi = mid - 1
    return lo


def paste_center(base, lay, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if scale != 1.0:
        lay = lay.resize((max(1, int(lay.width * scale)), max(1, int(lay.height * scale))), Image.LANCZOS)
    if rot:
        lay = lay.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 1.0:
        a = lay.getchannel("A").point(lambda v: int(v * alpha))
        lay = lay.copy()
        lay.putalpha(a)
    base.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))


def shadow(lay, offset=(5, 5), color=(200, 20, 80, 150), blur=2):
    sh = Image.new("RGBA", lay.size, color)
    sh.putalpha(lay.getchannel("A").point(lambda v: v * color[3] // 255))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    out = Image.new("RGBA", (lay.width + abs(offset[0]) + blur * 2, lay.height + abs(offset[1]) + blur * 2))
    out.alpha_composite(sh, (offset[0] + blur, offset[1] + blur))
    out.alpha_composite(lay, (blur, blur))
    return out


def sparkle(d, cx, cy, r, color=HOT):
    """Estrela de quatro pontas do logotipo."""
    pts = []
    for i in range(32):
        a = i / 32 * 2 * math.pi
        # curva côncava entre as pontas
        k = abs(math.cos(2 * a)) ** 3
        rr = r * (0.18 + 0.82 * k)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=color)


def ease_out_back(x, s=1.7):
    x -= 1
    return x * x * ((s + 1) * x + s) + 1


def ease_out(x):
    return 1 - (1 - x) ** 3


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


# ---------------------------------------------------------------- confete
rng = np.random.default_rng(7)
CONF = [
    dict(
        x=rng.uniform(0, W), y0=rng.uniform(-H, H), v=rng.uniform(40, 110),
        sw=rng.uniform(0.5, 2.0), ph=rng.uniform(0, 6.28), sz=rng.uniform(5, 11),
        c=HOT if rng.random() < 0.6 else WHITE,
    )
    for _ in range(70)
]


def confetti(img, t, amount=1.0):
    d = ImageDraw.Draw(img)
    n = int(len(CONF) * amount)
    for p in CONF[:n]:
        y = (p["y0"] + p["v"] * t) % (H + 40) - 20
        x = p["x"] + 14 * math.sin(t * p["sw"] + p["ph"])
        s = p["sz"]
        k = math.cos(t * 3 * p["sw"] + p["ph"])
        d.polygon(
            [(x - s, y), (x - s * 0.4, y - s * 0.5 * k), (x + s, y), (x + s * 0.4, y + s * 0.5 * k)],
            fill=p["c"],
        )


# ---------------------------------------------------------------- contagem
LABEL = None
NUM_CACHE = {}


def countdown_frame(f):
    t = f / FPS
    n = COUNT_S - int(t)  # 10 .. 1
    lt = t - int(t)  # 0..1 dentro do segundo
    final = n <= 3
    tint = 0.0
    if final:
        tint = 0.35 * max(0.0, 1 - lt * 2.5)
    img = background(t, tint)
    d = ImageDraw.Draw(img)

    # logotipo à esquerda
    logo = LOGO_SMALL
    img.alpha_composite(logo, (34, (H - logo.height) // 2 - 4))

    # rótulo
    lx = 34 + logo.width + 34
    img.alpha_composite(LABEL, (lx, (H - LABEL.height) // 2))

    # bloco inclinado rosa atrás do número
    cx, cy = 950, H // 2
    bw = 300
    pop = ease_out_back(clamp(lt / 0.28)) if lt < 0.28 else 1.0
    slab = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(slab)
    sk = int(H * 0.22)
    x0 = cx - bw // 2
    sd.polygon([(x0 + sk, 0), (x0 + bw + sk, 0), (x0 + bw - sk, H), (x0 - sk, H)], fill=HOT)
    img.alpha_composite(slab)

    # anel de pulso
    pr = 40 + lt * 260
    pa = int(200 * (1 - lt))
    ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((cx - pr, cy - pr, cx + pr, cy + pr), outline=(255, 255, 255, pa), width=6)
    img.alpha_composite(ring)

    # número
    txt = f"{n:02d}"
    if txt not in NUM_CACHE:
        NUM_CACHE[txt] = shadow(text_layer(txt, 178), (6, 6), (150, 10, 60, 170), 3)
    lay = NUM_CACHE[txt]
    scale = 0.55 + 0.45 * pop
    alpha = 1.0
    if lt > 0.88:
        k = (lt - 0.88) / 0.12
        scale *= 1 + 0.25 * k
        alpha = 1 - k
    paste_center(img, lay, cx + 4, cy + 2, scale, alpha)

    # estrelinhas
    for i, (sx, sy, sr) in enumerate([(cx + 182, 150, 15), (cx - 190, 160, 11), (cx + 175, 36, 9)]):
        k = 0.6 + 0.4 * math.sin(t * 6 + i * 2)
        sparkle(d, sx, sy, sr * k, WHITE if i == 1 else HOT)

    # barra de progresso do segundo
    d.rectangle((0, H - 8, W, H), fill=(255, 255, 255, 120))
    d.rectangle((0, H - 8, int(W * (1 - lt)), H), fill=HOT)
    return img


# ---------------------------------------------------------------- largada
WORD = "LARGADAAAA!"
SEG = 5.0  # cada variação dura 5 s
BIG = None


def style_punch(img, t, lt, variant):
    """Faixa rosa cheia, texto branco pulsando na batida."""
    bg = Image.new("RGBA", (W, H), HOT + (255,))
    if variant:
        bg = background(t, 0.0)
    img.paste(bg)
    beat = (t * 2) % 1
    s = 1.0 + 0.10 * (1 - ease_out(clamp(beat / 0.5)))
    col = WHITE if not variant else HOT
    lay = BIG_W if not variant else BIG_H
    confetti(img, t, 0.7)
    paste_center(img, lay, W / 2, H / 2 + 2, s * 0.92)


def style_ticker(img, t, lt, variant):
    """Letreiro corrido legível."""
    img.paste(background(t))
    unit = TICK_UNIT
    speed = 260
    off = -((lt * speed) % unit.width)
    y = (H - unit.height) // 2
    x = off
    while x < W:
        img.alpha_composite(unit, (int(x), y))
        x += unit.width
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 9), fill=HOT)
    d.rectangle((0, H - 9, W, H), fill=HOT)


def style_letters(img, t, lt, variant):
    """Letras caindo uma a uma e depois ondulando."""
    img.paste(background(t, 0.0) if not variant else Image.new("RGBA", (W, H), WHITE + (255,)))
    col = WHITE if not variant else HOT
    lays = LETTERS_W if not variant else LETTERS_H
    total_w = sum(l.width for l in lays) + LETTER_GAP * (len(lays) - 1)
    x = (W - total_w) / 2
    for i, l in enumerate(lays):
        st = i * 0.09
        k = clamp((lt - st) / 0.35)
        if k <= 0:
            x += l.width + LETTER_GAP
            continue
        dy = (1 - ease_out_back(k, 2.2)) * -H
        wave_y = math.sin(t * 7 - i * 0.6) * 6 if lt > 1.4 else 0
        lay = l
        if not variant:
            lay = shadow(l, (5, 5), (200, 20, 80, 160), 2)
        img.alpha_composite(lay, (int(x), int((H - l.height) / 2 + dy + wave_y)))
        x += l.width + LETTER_GAP
    if variant:
        d = ImageDraw.Draw(img)
        for i in range(6):
            sparkle(d, 60 + i * 210, 30 if i % 2 else 160, 10 + 4 * math.sin(t * 5 + i), HOT)


def style_grow(img, t, lt, variant):
    """LARGADA ganhando As até ficar LARGADAAAA!"""
    img.paste(background(t, 0.0))
    steps = ["LARGADA", "LARGADAA", "LARGADAAA", "LARGADAAAA", "LARGADAAAA!"]
    i = min(len(steps) - 1, int(lt / 0.45))
    lay = GROW[i]
    k = clamp((lt - i * 0.45) / 0.2)
    s = 1.12 - 0.12 * ease_out(k)
    if i == len(steps) - 1:
        confetti(img, t, 1.0)
    paste_center(img, lay, W / 2, H / 2, s)


def style_flash(img, t, lt, variant):
    """Alterna rosa e branco a cada 0,5 s (abaixo de 3 Hz)."""
    on = int(t * 2) % 2 == 0
    img.paste(Image.new("RGBA", (W, H), (HOT if on else WHITE) + (255,)))
    lay = BIG_W if on else BIG_H
    d = ImageDraw.Draw(img)
    # faixas diagonais decorativas nas laterais
    c = WHITE if on else HOT
    for i in range(4):
        x0 = -40 + i * 26 + (t * 60) % 26
        d.polygon([(x0, H), (x0 + 12, H), (x0 + 12 + 50, 0), (x0 + 50, 0)], fill=c)
        x1 = W - 120 + i * 26 + (t * 60) % 26
        d.polygon([(x1, H), (x1 + 12, H), (x1 + 12 + 50, 0), (x1 + 50, 0)], fill=c)
    paste_center(img, lay, W / 2, H / 2 + 2, 0.86)


def style_wipe(img, t, lt, variant):
    """Contorno branco sendo preenchido de rosa, com o logotipo."""
    img.paste(background(t, 0.0))
    logo = LOGO_SMALL
    img.alpha_composite(logo, (30, (H - logo.height) // 2 - 4))
    area_x = 30 + logo.width + 30
    area_w = W - area_x - 30
    outline, filled = WIPE_O, WIPE_F
    cx = area_x + area_w / 2
    x0 = int(cx - outline.width / 2)
    y0 = (H - outline.height) // 2
    img.alpha_composite(outline, (x0, y0))
    k = ease_out(clamp(lt / 1.6))
    cw = int(filled.width * k)
    if cw > 0:
        img.alpha_composite(filled.crop((0, 0, cw, filled.height)), (x0, y0))
    if lt > 1.6:
        d = ImageDraw.Draw(img)
        for i in range(3):
            sparkle(d, x0 + filled.width - 10 - i * 140, 26 + (i % 2) * 140, 12 + 5 * math.sin(t * 6 + i), WHITE)


STYLES = [style_punch, style_ticker, style_letters, style_grow, style_flash, style_wipe]


def largada_frame(f):
    t = f / FPS  # tempo global
    lt_all = t - COUNT_S
    seg = int(lt_all / SEG)
    lt = lt_all - seg * SEG
    style = STYLES[seg % len(STYLES)]
    variant = (seg // len(STYLES)) % 2 == 1
    img = Image.new("RGBA", (W, H))
    style(img, t, lt, variant)

    # explosão inicial no primeiro segundo da largada
    if lt_all < 0.6:
        k = lt_all / 0.6
        fl = Image.new("RGBA", (W, H), (255, 255, 255, int(255 * (1 - k))))
        img.alpha_composite(fl)

    # transição em faixa diagonal entre variações
    tr = 0.22
    if seg > 0 and lt < tr:
        k = lt / tr
        wipe = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dd = ImageDraw.Draw(wipe)
        xa = -300 + k * (W + 600)
        dd.polygon([(xa, 0), (xa + 260, 0), (xa + 200, H), (xa - 60, H)], fill=HOT)
        dd.polygon([(xa + 270, 0), (xa + 300, 0), (xa + 240, H), (xa + 210, H)], fill=WHITE)
        img.alpha_composite(wipe)
    return img


# ---------------------------------------------------------------- preparação
def prepare():
    global LOGO, LOGO_SMALL, LABEL, BIG_W, BIG_H, TICK_UNIT, LETTERS_W, LETTERS_H, LETTER_GAP
    global GROW, WIPE_O, WIPE_F
    LOGO = load_logo()
    LOGO_SMALL = logo_scaled(112)

    l1 = text_layer("A LARGADA", 48, fill=HOT)
    l2 = text_layer("COMEÇA EM", 48, fill=WHITE, stroke=0)
    l2 = shadow(l2, (3, 3), (200, 20, 80, 160), 1)
    LABEL = Image.new("RGBA", (max(l1.width, l2.width) + 10, l1.height + l2.height + 12), (0, 0, 0, 0))
    LABEL.alpha_composite(l1, (0, 0))
    LABEL.alpha_composite(l2, (0, l1.height + 12))

    size = fit_size(WORD, W - 110, H - 40)
    BIG_W = shadow(text_layer(WORD, size, fill=WHITE), (6, 6), (150, 10, 60, 170), 3)
    BIG_H = shadow(text_layer(WORD, size, fill=HOT), (6, 6), (255, 255, 255, 230), 1)

    tsize = 128
    unit_txt = shadow(text_layer(WORD, tsize, fill=HOT, stroke=4, stroke_fill=WHITE), (5, 5), (255, 255, 255, 200), 1)
    gap = 120
    TICK_UNIT = Image.new("RGBA", (unit_txt.width + gap, unit_txt.height), (0, 0, 0, 0))
    TICK_UNIT.alpha_composite(unit_txt, (0, 0))
    ImageDraw.Draw(TICK_UNIT)
    star = Image.new("RGBA", (gap, unit_txt.height), (0, 0, 0, 0))
    sparkle(ImageDraw.Draw(star), gap / 2, unit_txt.height / 2, 30, WHITE)
    TICK_UNIT.alpha_composite(star, (unit_txt.width, 0))

    lsize = fit_size(WORD, W - 150, H - 46)
    LETTERS_W = [text_layer(ch, lsize, fill=WHITE) for ch in WORD]
    LETTERS_H = [text_layer(ch, lsize, fill=HOT) for ch in WORD]
    LETTER_GAP = 4

    GROW = []
    for s in ["LARGADA", "LARGADAA", "LARGADAAA", "LARGADAAAA", "LARGADAAAA!"]:
        gs = min(fit_size(s, W - 110, H - 40), size)
        GROW.append(shadow(text_layer(s, gs, fill=WHITE), (6, 6), (150, 10, 60, 170), 3))

    area_w = W - (30 + LOGO_SMALL.width + 30) - 30
    ws = fit_size(WORD, area_w, H - 44, stroke=4)
    WIPE_O = text_layer(WORD, ws, fill=(255, 255, 255, 0), stroke=4, stroke_fill=WHITE)
    WIPE_F = text_layer(WORD, ws, fill=HOT, stroke=4, stroke_fill=WHITE)


# ---------------------------------------------------------------- áudio
def audio(path):
    sr = 44100
    n = int((COUNT_S + LARGADA_S) * sr)
    out = np.zeros(n, np.float32)

    def add(sig, t0):
        i = int(t0 * sr)
        j = min(n, i + len(sig))
        out[i:j] += sig[: j - i]

    def tone(freq, dur, vol=0.5, decay=8.0):
        tt = np.arange(int(dur * sr)) / sr
        env = np.exp(-tt * decay) * np.clip(tt * 400, 0, 1)
        return (np.sin(2 * np.pi * freq * tt) + 0.3 * np.sin(4 * np.pi * freq * tt)) * env * vol

    for s in range(COUNT_S):
        n_left = COUNT_S - s
        add(tone(1046 if n_left <= 3 else 784, 0.35, 0.45), s)

    # buzina de largada
    tt = np.arange(int(1.6 * sr)) / sr
    env = np.clip(tt * 30, 0, 1) * np.clip((1.6 - tt) * 3, 0, 1)
    horn = sum(np.sign(np.sin(2 * np.pi * f * tt)) * 0.12 for f in (466, 587, 698))
    add(horn * env, COUNT_S)

    # batida animada de 128 bpm durante a largada
    beat = 60 / 128
    tk = np.arange(int(0.35 * sr)) / sr
    kick = np.sin(2 * np.pi * (50 + 120 * np.exp(-tk * 30)) * tk) * np.exp(-tk * 9) * 0.6
    th = np.arange(int(0.06 * sr)) / sr
    hat = np.random.default_rng(1).uniform(-1, 1, len(th)) * np.exp(-th * 60) * 0.18
    clap_t = np.arange(int(0.18 * sr)) / sr
    clap = np.random.default_rng(2).uniform(-1, 1, len(clap_t)) * np.exp(-clap_t * 22) * 0.28
    bass_notes = [55, 55, 65.4, 49]
    t0 = COUNT_S + 0.9
    i = 0
    while t0 + i * beat < COUNT_S + LARGADA_S - 0.5:
        bt = t0 + i * beat
        add(kick, bt)
        add(hat, bt + beat / 2)
        if i % 2 == 1:
            add(clap, bt)
        f = bass_notes[(i // 8) % 4]
        tb = np.arange(int(beat * 0.45 * sr)) / sr
        add(np.sign(np.sin(2 * np.pi * f * 2 * tb)) * np.exp(-tb * 6) * 0.10, bt + beat / 2)
        i += 1

    # fade final
    fo = int(1.5 * sr)
    out[-fo:] *= np.linspace(1, 0, fo)
    out = np.tanh(out * 1.2) * 0.85
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def main():
    os.makedirs(os.path.join(BUILD, "frames"), exist_ok=True)
    prepare()
    only = [int(a) for a in sys.argv[1:]]
    frames = only if only else range(TOTAL)
    for f in frames:
        img = countdown_frame(f) if f < COUNT_S * FPS else largada_frame(f)
        img.convert("RGB").save(os.path.join(BUILD, "frames", f"{f:05d}.png"), compress_level=1)
    if not only:
        audio(os.path.join(BUILD, "audio.wav"))


if __name__ == "__main__":
    main()

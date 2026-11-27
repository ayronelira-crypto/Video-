// =====================================================================
//  Vinheta "SENSACIONAL GLADSTONE SHOW" — 1080x1920 (9:16), 18 s
//  Cada quadro é uma função pura do tempo: render(t). Assim a renderização
//  quadro a quadro (render.js) é determinística e sincroniza com o áudio.
// =====================================================================
const W = 1080, H = 1920, DURATION = 18;
const cv = document.getElementById('c');
const ctx = cv.getContext('2d');

// ---------- utilitários ----------
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const lerp = (a, b, k) => a + (b - a) * k;
const easeOut = k => 1 - Math.pow(1 - k, 3);
const easeInOut = k => k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
const easeOutBack = (k, s = 1.9) => 1 + (s + 1) * Math.pow(k - 1, 3) + s * Math.pow(k - 1, 2);
const easeOutElastic = k => k === 0 ? 0 : k === 1 ? 1 :
  Math.pow(2, -10 * k) * Math.sin((k * 10 - .75) * (2 * Math.PI / 3)) + 1;
function rng(seed) { // mulberry32
  return function () {
    seed |= 0; seed = seed + 0x6D2B79F5 | 0;
    let r = Math.imul(seed ^ seed >>> 15, 1 | seed);
    r = r + Math.imul(r ^ r >>> 7, 61 | r) ^ r;
    return ((r ^ r >>> 14) >>> 0) / 4294967296;
  };
}
const hash = (n) => { const x = Math.sin(n * 127.1) * 43758.5453; return x - Math.floor(x); };

// ---------- texto estilizado ----------
// Desenha texto "de desenho animado": sombra, contorno branco largo,
// contorno escuro, preenchimento em gradiente.
function fancyText(str, x, y, size, o = {}) {
  const font = o.font || 'Luckiest';
  ctx.save();
  ctx.font = `${size}px ${font}`;
  let w = ctx.measureText(str).width;
  let s = 1;
  if (o.maxWidth && w > o.maxWidth) s = o.maxWidth / w;
  ctx.translate(x, y);
  if (o.rot) ctx.rotate(o.rot);
  ctx.scale(s * (o.sx || 1), s * (o.sy || 1));
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round';
  ctx.globalAlpha = o.alpha ?? 1;
  const dy = size * 0.06; // fonte com baseline visual um pouco alta
  // sombra sólida
  if (o.shadow !== false) {
    ctx.fillStyle = o.shadowColor || 'rgba(40,0,60,.85)';
    ctx.strokeStyle = o.shadowColor || 'rgba(40,0,60,.85)';
    ctx.lineWidth = size * 0.30;
    ctx.strokeText(str, size * 0.04, dy + size * 0.10);
    ctx.fillText(str, size * 0.04, dy + size * 0.10);
  }
  if (o.outer !== false) {
    ctx.strokeStyle = o.outer || '#ffffff';
    ctx.lineWidth = size * 0.28;
    ctx.strokeText(str, 0, dy);
  }
  ctx.strokeStyle = o.stroke || '#3a0066';
  ctx.lineWidth = size * 0.16;
  ctx.strokeText(str, 0, dy);
  const cols = o.colors || ['#fff7b0', '#ffd000', '#ff8a00'];
  const g = ctx.createLinearGradient(0, -size * .45, 0, size * .45);
  cols.forEach((c, i) => g.addColorStop(i / (cols.length - 1), c));
  ctx.fillStyle = g;
  ctx.fillText(str, 0, dy);
  // brilho superior
  if (o.gloss !== false) {
    ctx.save();
    ctx.beginPath();
    ctx.rect(-w, -size, w * 2, size * 0.78);
    ctx.clip();
    ctx.globalAlpha = (o.alpha ?? 1) * 0.35;
    ctx.fillStyle = '#ffffff';
    ctx.fillText(str, 0, dy - size * 0.02);
    ctx.restore();
  }
  ctx.restore();
  return w * s;
}

// Texto em arco (estilo circo/auditório), com entrada letra por letra.
function arcText(str, cx, cy, radius, size, t, t0, o = {}) {
  ctx.save();
  ctx.font = `${size}px Luckiest`;
  const letters = [...str];
  const widths = letters.map(l => ctx.measureText(l).width + size * 0.04);
  const total = widths.reduce((a, b) => a + b, 0);
  const span = total / radius;
  let ang = -Math.PI / 2 - span / 2;
  ctx.restore();
  letters.forEach((l, i) => {
    const a = ang + widths[i] / 2 / radius;
    ang += widths[i] / radius;
    const k = seg(t, t0 + i * 0.045, t0 + i * 0.045 + 0.45);
    if (k <= 0) return;
    const sc = easeOutElastic(k);
    const bob = Math.sin(t * 6 + i * 0.7) * size * 0.04 * seg(t, t0 + 1, t0 + 1.5);
    const px = cx + Math.cos(a) * radius;
    const py = cy + Math.sin(a) * radius + bob;
    fancyText(l, px, py, size, {
      rot: a + Math.PI / 2, sx: sc, sy: sc,
      colors: o.colors || ['#ffffff', '#ffe3f3', '#ff9ad5'],
      stroke: o.stroke || '#b0003a', gloss: false,
    });
  });
}

// ---------- elementos de cenário ----------
function sunburst(cx, cy, rot, c1, c2, rays = 22) {
  ctx.save();
  ctx.fillStyle = c2;
  ctx.fillRect(-120, -120, W + 240, H + 240);
  ctx.translate(cx, cy);
  ctx.rotate(rot);
  ctx.fillStyle = c1;
  const R = 2400;
  for (let i = 0; i < rays; i++) {
    const a0 = (i / rays) * Math.PI * 2;
    const a1 = a0 + Math.PI / rays;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(Math.cos(a0) * R, Math.sin(a0) * R);
    ctx.lineTo(Math.cos(a1) * R, Math.sin(a1) * R);
    ctx.closePath();
    ctx.fill();
  }
  ctx.restore();
  // vinheta radial
  const g = ctx.createRadialGradient(cx, cy, 120, cx, cy, 1250);
  g.addColorStop(0, 'rgba(255,255,255,.55)');
  g.addColorStop(0.25, 'rgba(255,255,255,0)');
  g.addColorStop(1, 'rgba(30,0,50,.75)');
  ctx.fillStyle = g;
  ctx.fillRect(-120, -120, W + 240, H + 240);
}

function curtains(open, t) {
  // open: 0 fechada, 1 totalmente aberta
  const off = easeInOut(open) * 620;
  for (const side of [-1, 1]) {
    ctx.save();
    const x0 = side < 0 ? -off : W / 2 + off;
    const wd = W / 2 + 30;
    ctx.translate(side < 0 ? x0 : x0 - 30, 0);
    const folds = 7;
    for (let f = 0; f < folds; f++) {
      const fw = wd / folds;
      const sway = Math.sin(t * 2 + f) * 4 * (1 - open);
      const g = ctx.createLinearGradient(f * fw, 0, (f + 1) * fw, 0);
      g.addColorStop(0, '#4a0008');
      g.addColorStop(0.35, '#d2142b');
      g.addColorStop(0.55, '#ff3b4f');
      g.addColorStop(0.8, '#9c0a1d');
      g.addColorStop(1, '#3a0006');
      ctx.fillStyle = g;
      ctx.fillRect(f * fw + sway, 0, fw + 1, H);
    }
    // franja dourada na barra
    ctx.fillStyle = '#ffc93c';
    ctx.fillRect(0, H - 60, wd, 14);
    ctx.restore();
  }
  // sombra no rodapé
  const g = ctx.createLinearGradient(0, H - 400, 0, H);
  g.addColorStop(0, 'rgba(0,0,0,0)');
  g.addColorStop(1, 'rgba(0,0,0,.6)');
  ctx.fillStyle = g;
  ctx.fillRect(0, H - 400, W, 400);
}

function valance(y) {
  // bandô superior da cortina, com ondas e borda dourada
  ctx.save();
  ctx.translate(0, y);
  const g = ctx.createLinearGradient(0, 0, 0, 230);
  g.addColorStop(0, '#5a0010');
  g.addColorStop(1, '#c4122a');
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.moveTo(0, -10);
  ctx.lineTo(W, -10);
  ctx.lineTo(W, 170);
  const n = 6;
  for (let i = n; i > 0; i--) {
    const x1 = (i / n) * W, x0 = ((i - 1) / n) * W;
    ctx.quadraticCurveTo((x0 + x1) / 2, 290, x0, 170);
  }
  ctx.closePath();
  ctx.fill();
  ctx.strokeStyle = '#ffc93c';
  ctx.lineWidth = 12;
  ctx.beginPath();
  ctx.moveTo(W, 170);
  for (let i = n; i > 0; i--) {
    const x1 = (i / n) * W, x0 = ((i - 1) / n) * W;
    ctx.quadraticCurveTo((x0 + x1) / 2, 290, x0, 170);
  }
  ctx.stroke();
  ctx.restore();
}

function spotlight(x, y, ang, len, spread, color, alpha) {
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(ang);
  const g = ctx.createLinearGradient(0, 0, 0, len);
  g.addColorStop(0, color.replace('A', alpha));
  g.addColorStop(1, color.replace('A', 0));
  ctx.fillStyle = g;
  ctx.globalCompositeOperation = 'lighter';
  ctx.beginPath();
  ctx.moveTo(-14, 0);
  ctx.lineTo(14, 0);
  ctx.lineTo(Math.tan(spread) * len, len);
  ctx.lineTo(-Math.tan(spread) * len, len);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}

function spotCircle(x, y, r, alpha) {
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, `rgba(255,240,200,${alpha})`);
  g.addColorStop(1, 'rgba(255,240,200,0)');
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.ellipse(x, y, r, r * 0.42, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

function marquee(t, alpha) {
  if (alpha <= 0) return;
  ctx.save();
  ctx.globalAlpha = alpha;
  const inset = 34, step = 62;
  const pts = [];
  for (let x = inset; x <= W - inset; x += step) pts.push([x, inset]);
  for (let y = inset + step; y <= H - inset; y += step) pts.push([W - inset, y]);
  for (let x = W - inset - step; x >= inset; x -= step) pts.push([x, H - inset]);
  for (let y = H - inset - step; y > inset; y -= step) pts.push([inset, y]);
  // moldura
  ctx.strokeStyle = '#ffb300';
  ctx.lineWidth = 46;
  ctx.globalAlpha = alpha * 0.9;
  ctx.strokeRect(inset, inset, W - inset * 2, H - inset * 2);
  ctx.strokeStyle = '#8a0040';
  ctx.lineWidth = 6;
  ctx.strokeRect(inset - 23, inset - 23, W - (inset - 23) * 2, H - (inset - 23) * 2);
  ctx.strokeRect(inset + 23, inset + 23, W - (inset + 23) * 2, H - (inset + 23) * 2);
  ctx.globalAlpha = alpha;
  const phase = Math.floor(t * 14);
  pts.forEach(([x, y], i) => {
    const on = (i + phase) % 3 === 0;
    ctx.beginPath();
    ctx.arc(x, y, 13, 0, Math.PI * 2);
    if (on) {
      ctx.shadowColor = '#fff3a0';
      ctx.shadowBlur = 28;
      ctx.fillStyle = '#fffbe0';
    } else {
      ctx.shadowBlur = 0;
      ctx.fillStyle = '#b86a00';
    }
    ctx.fill();
  });
  ctx.restore();
}

function starShape(cx, cy, rOut, rIn, n, rot) {
  ctx.beginPath();
  for (let i = 0; i < n * 2; i++) {
    const r = i % 2 === 0 ? rOut : rIn;
    const a = rot + (i / (n * 2)) * Math.PI * 2;
    const x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r;
    i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
  }
  ctx.closePath();
}

function sparkle(x, y, s, alpha) {
  if (alpha <= 0 || s <= 0) return;
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.fillStyle = '#ffffff';
  ctx.shadowColor = '#fff6a0';
  ctx.shadowBlur = 20;
  ctx.beginPath();
  ctx.moveTo(x, y - s);
  ctx.quadraticCurveTo(x, y, x + s, y);
  ctx.quadraticCurveTo(x, y, x, y + s);
  ctx.quadraticCurveTo(x, y, x - s, y);
  ctx.quadraticCurveTo(x, y, x, y - s);
  ctx.fill();
  ctx.restore();
}

function showBadge(cx, cy, r, t, scale) {
  if (scale <= 0) return;
  ctx.save();
  ctx.translate(cx, cy);
  ctx.scale(scale, scale);
  ctx.rotate(-0.1 + Math.sin(t * 3) * 0.04);
  // sombra
  ctx.fillStyle = 'rgba(40,0,60,.8)';
  starShape(10, 16, r, r * 0.8, 22, t * 0.6);
  ctx.fill();
  ctx.fillStyle = '#ffffff';
  starShape(0, 0, r + 12, r * 0.8 + 12, 22, t * 0.6);
  ctx.fill();
  const g = ctx.createRadialGradient(0, -r * 0.3, 10, 0, 0, r);
  g.addColorStop(0, '#ff6b81');
  g.addColorStop(1, '#c8002e');
  ctx.fillStyle = g;
  starShape(0, 0, r, r * 0.8, 22, t * 0.6);
  ctx.fill();
  ctx.restore();
  fancyText('SHOW', cx, cy, 150 * scale, {
    font: 'Bungee', rot: -0.1 + Math.sin(t * 3) * 0.04,
    colors: ['#ffffff', '#fff3c4', '#ffd36a'], stroke: '#5c0018', outer: false,
  });
}

function ribbon(cx, cy, w, h, text, t, k) {
  if (k <= 0) return;
  ctx.save();
  ctx.translate(cx, cy);
  ctx.scale(easeOutBack(k), easeOutBack(k));
  ctx.rotate(Math.sin(t * 2.5) * 0.015);
  // pontas
  ctx.fillStyle = '#5b009c';
  for (const s of [-1, 1]) {
    ctx.beginPath();
    ctx.moveTo(s * (w / 2 - 20), -h / 2 + 24);
    ctx.lineTo(s * (w / 2 + 70), -h / 2 + 24);
    ctx.lineTo(s * (w / 2 + 30), 24);
    ctx.lineTo(s * (w / 2 + 70), h / 2 + 24);
    ctx.lineTo(s * (w / 2 - 20), h / 2 + 24);
    ctx.closePath();
    ctx.fill();
  }
  const g = ctx.createLinearGradient(0, -h / 2, 0, h / 2);
  g.addColorStop(0, '#b44dff');
  g.addColorStop(1, '#7a00d9');
  ctx.fillStyle = g;
  ctx.strokeStyle = '#ffffff';
  ctx.lineWidth = 8;
  ctx.beginPath();
  ctx.roundRect(-w / 2, -h / 2, w, h, 18);
  ctx.fill();
  ctx.stroke();
  ctx.restore();
  ctx.save();
  ctx.translate(cx, cy);
  ctx.scale(easeOutBack(k), easeOutBack(k));
  ctx.rotate(Math.sin(t * 2.5) * 0.015);
  ctx.font = '50px Bungee';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillStyle = '#ffffff';
  ctx.fillText(text, 0, 4, w - 60);
  ctx.restore();
}

function applauseSign(cx, cy, t, k) {
  if (k <= 0) return;
  const on = Math.floor(t * 4) % 2 === 0;
  ctx.save();
  ctx.translate(cx, cy);
  ctx.scale(easeOutBack(k), easeOutBack(k));
  const w = 700, h = 170;
  ctx.fillStyle = '#1a0010';
  ctx.beginPath();
  ctx.roundRect(-w / 2 - 14, -h / 2 - 14, w + 28, h + 28, 26);
  ctx.fill();
  ctx.fillStyle = on ? '#ff1744' : '#5e0016';
  if (on) { ctx.shadowColor = '#ff1744'; ctx.shadowBlur = 60; }
  ctx.beginPath();
  ctx.roundRect(-w / 2, -h / 2, w, h, 18);
  ctx.fill();
  ctx.shadowBlur = 0;
  // lâmpadas
  for (let i = 0; i < 12; i++) {
    const x = -w / 2 + 30 + i * ((w - 60) / 11);
    for (const y of [-h / 2 - 2, h / 2 + 2]) {
      ctx.beginPath();
      ctx.arc(x, y, 8, 0, Math.PI * 2);
      ctx.fillStyle = (i + Math.floor(t * 10)) % 2 ? '#fff6c0' : '#a86a00';
      ctx.fill();
    }
  }
  ctx.font = '96px Bungee';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillStyle = on ? '#ffffff' : '#ff8fa3';
  if (on) { ctx.shadowColor = '#ffffff'; ctx.shadowBlur = 30; }
  ctx.fillText('APLAUSOS!', 0, 8);
  ctx.restore();
}

function liveBadge(t) {
  ctx.save();
  ctx.translate(96, 236);
  ctx.fillStyle = 'rgba(0,0,0,.55)';
  ctx.beginPath();
  ctx.roundRect(0, -36, 250, 72, 14);
  ctx.fill();
  const on = Math.floor(t * 2) % 2 === 0;
  ctx.beginPath();
  ctx.arc(38, 0, 15, 0, Math.PI * 2);
  ctx.fillStyle = on ? '#ff1f3d' : '#5a0010';
  if (on) { ctx.shadowColor = '#ff1f3d'; ctx.shadowBlur = 24; }
  ctx.fill();
  ctx.shadowBlur = 0;
  ctx.font = '40px Bungee';
  ctx.fillStyle = '#ffffff';
  ctx.textBaseline = 'middle';
  ctx.fillText('AO VIVO', 66, 4);
  ctx.restore();
}

// ---------- partículas (forma fechada, sem estado) ----------
const CONFETTI_COLORS = ['#ff1744', '#ffd600', '#00e5ff', '#76ff03', '#ff4081', '#ffffff', '#7c4dff', '#ff9100'];
function makeBurst(seed, n, origin) {
  const r = rng(seed);
  return Array.from({ length: n }, () => {
    const o = origin(r);
    return {
      x: o.x, y: o.y, vx: o.vx, vy: o.vy,
      w: 14 + r() * 18, h: 8 + r() * 12,
      rot: r() * 6.28, vr: (r() - .5) * 14,
      flut: 2 + r() * 5, fa: 10 + r() * 40, ph: r() * 6.28,
      col: CONFETTI_COLORS[Math.floor(r() * CONFETTI_COLORS.length)],
      life: 2.5 + r() * 2.5,
    };
  });
}
const bursts = [
  { t0: 4.65, ps: makeBurst(11, 160, r => { // canhões nos cantos inferiores
      const left = r() < .5;
      const sp = 1900 + r() * 1300;
      const a = (left ? -62 : -118) * Math.PI / 180 + (r() - .5) * 0.45;
      return { x: left ? 60 : W - 60, y: H - 200, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp };
    }) },
  { t0: 14.0, ps: makeBurst(23, 200, r => { // explosão central no "L!"
      const a = r() * Math.PI * 2, sp = 600 + r() * 2200;
      return { x: W / 2, y: 1330, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - 700 };
    }) },
  { t0: 15.5, ps: makeBurst(37, 170, r => ({ // chuva final
      x: r() * W, y: -40 - r() * 900, vx: (r() - .5) * 200, vy: 150 + r() * 250 })) },
];
function drawConfetti(t) {
  const G = 1500, DRAG = 1.6;
  for (const b of bursts) {
    const tau = t - b.t0;
    if (tau < 0) continue;
    for (const p of b.ps) {
      if (tau > p.life + 2) continue;
      // arrasto linear com solução analítica + gravidade até velocidade terminal
      const e = (1 - Math.exp(-DRAG * tau)) / DRAG;
      const vt = G / DRAG;
      const x = p.x + p.vx * e + Math.sin(tau * p.flut + p.ph) * p.fa * clamp(tau);
      const y = p.y + p.vy * e + vt * (tau - e) * 0.55;
      if (y > H + 50 || x < -60 || x > W + 60) continue;
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(p.rot + p.vr * tau);
      ctx.scale(1, Math.cos(tau * p.flut * 1.3 + p.ph));
      ctx.fillStyle = p.col;
      ctx.fillRect(-p.w / 2, -p.h / 2, p.w, p.h);
      ctx.restore();
    }
  }
}

function emojiRain(t, a, b) {
  const k = seg(t, a, a + 0.3) * (1 - seg(t, b - 0.3, b));
  if (k <= 0) return;
  const set = ['👏', '🎤', '⭐', '🎉', '💰', '👏', '🌟', '🥳'];
  ctx.save();
  ctx.globalAlpha = k;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  for (let i = 0; i < 18; i++) {
    const speed = 260 + hash(i + 3) * 260;
    const side = i % 2 === 0 ? hash(i) * 220 + 90 : W - 90 - hash(i) * 220;
    const y = ((t - a) * speed + hash(i + 9) * 2200) % 2200 - 140;
    const sz = 64 + hash(i + 5) * 40;
    ctx.font = `${sz}px "Noto Color Emoji"`;
    ctx.save();
    ctx.translate(side + Math.sin(t * 2 + i) * 30, y);
    ctx.rotate(Math.sin(t * 3 + i) * 0.4);
    ctx.fillText(set[i % set.length], 0, 0);
    ctx.restore();
  }
  ctx.restore();
}

function speedLines(t, cx, cy, alpha) {
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.fillStyle = '#ffffff';
  const f = Math.floor(t * 20);
  for (let i = 0; i < 60; i++) {
    if (hash(i * 7 + f) < 0.45) continue;
    const a = hash(i * 13 + f * 3) * Math.PI * 2;
    const r0 = 520 + hash(i + f) * 300, r1 = r0 + 400 + hash(i * 3 + f) * 700;
    const wd = 0.004 + hash(i * 5) * 0.01;
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(a - wd) * r0, cy + Math.sin(a - wd) * r0);
    ctx.lineTo(cx + Math.cos(a) * r1, cy + Math.sin(a) * r1);
    ctx.lineTo(cx + Math.cos(a + wd) * r0, cy + Math.sin(a + wd) * r0);
    ctx.fill();
  }
  ctx.restore();
}

// ---------- logotipo principal ----------
function drawLogo(t, t0, speed = 1) {
  const L = (x) => t0 + x / speed; // tempos relativos
  const cy = 820;
  // "SENSACIONAL" em arco
  arcText('SENSACIONAL', W / 2, cy + 470, 760, 112, t, L(0.0));
  // "GLADSTONE": desce gigante e assenta com efeito elástico
  const kg = seg(t, L(0.55), L(1.15));
  if (kg > 0) {
    const sc = lerp(3.2, 1, easeOutElastic(kg));
    const wob = Math.sin(t * 5) * 0.02 * seg(t, L(1.4), L(1.8));
    const breathe = 1 + Math.sin(t * 4.2) * 0.025 * seg(t, L(1.4), L(1.8));
    fancyText('GLADSTONE', W / 2, cy + 40, 230, {
      maxWidth: 980, sx: sc * breathe, sy: sc * breathe, rot: wob, alpha: clamp(kg * 4),
      colors: ['#fffbd0', '#ffd500', '#ff9800', '#ff6a00'],
    });
  }
  // selo "SHOW"
  const ks = seg(t, L(1.1), L(1.7));
  showBadge(W / 2, cy + 330, 175, t, easeOutElastic(ks));
  // brilhos
  for (let i = 0; i < 9; i++) {
    const px = 140 + hash(i + 40) * 800, py = cy - 260 + hash(i + 70) * 720;
    const tw = Math.sin(t * 5 + i * 2.1);
    sparkle(px, py, 34 * Math.max(0, tw), seg(t, L(1.2), L(1.5)));
  }
}


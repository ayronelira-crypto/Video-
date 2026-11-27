// Renderiza index.html quadro a quadro (30 fps) e grava os PNGs em ./frames
// Uso: node render.js [inicio_s] [fim_s]   (sem argumentos: vídeo inteiro)
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const FPS = 30;
(async () => {
  const out = path.join(__dirname, 'frames');
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.join(__dirname, 'index.html') + '?render');
  await page.evaluate(() => window.ready);
  const dur = await page.evaluate(() => window.DURATION);
  const a = parseFloat(process.argv[2] ?? 0), b = parseFloat(process.argv[3] ?? dur);
  const canvas = await page.$('canvas');
  for (let f = Math.round(a * FPS); f < Math.round(b * FPS); f++) {
    await page.evaluate(t => window.render(t), f / FPS);
    await canvas.screenshot({ path: path.join(out, `f${String(f).padStart(4, '0')}.png`) });
    if (f % 60 === 0) console.log(`quadro ${f}`);
  }
  await browser.close();
})();

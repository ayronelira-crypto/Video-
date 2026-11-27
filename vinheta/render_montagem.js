// Renderiza uma camada gráfica (página HTML com transparência) e a compõe,
// quadro a quadro e direto pelo pipe, sobre <pasta>/base.mp4, juntando o áudio
// original dos vídeos (<pasta>/falas.wav) com a trilha (<pasta>/musica.wav).
// Uso: node render_montagem.js [saida.mp4] [pagina.html] [pasta] [granulacao 0..20]
const { chromium } = require('playwright');
const { spawn, spawnSync } = require('child_process');
const path = require('path');

const FPS = 30;
const dir = __dirname;
const out = process.argv[2] || path.join(dir, '..', 'Gleidston_Melhores_Momentos.mp4');
const pageFile = process.argv[3] || 'montagem.html';
const build = path.join(dir, process.argv[4] || 'build');
const grain = parseInt(process.argv[5] || '0', 10);
const MUSIC_VOL = process.env.MUSIC_VOL || '0.85';

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('pageerror', e => console.error('ERRO NA PÁGINA:', e.message));
  await page.goto('file://' + path.join(dir, pageFile));
  await page.evaluate(() => window.ready);
  const total = await page.evaluate(() => window.DURATION);
  const frames = Math.round(total * FPS);

  // 1) mistura de áudio em separado (fala original + trilha), normalizada para o Instagram
  const mix = path.join(build, 'mix.wav');
  const am = spawnSync('ffmpeg', ['-loglevel', 'error', '-y',
    '-i', path.join(build, 'falas.wav'), '-i', path.join(build, 'musica.wav'),
    '-filter_complex', '[0:a]volume=1.0[a0];[1:a]volume=' + MUSIC_VOL + '[a1];' +
    '[a0][a1]amix=inputs=2:normalize=0,alimiter=limit=0.95,loudnorm=I=-14:TP=-1.0:LRA=11,aresample=44100[a]',
    '-map', '[a]', '-c:a', 'pcm_s16le', mix], { stdio: 'inherit' });
  if (am.status !== 0) throw new Error('falha na mistura de áudio');

  // 2) composição quadro a quadro
  const ff = spawn('ffmpeg', [
    '-loglevel', 'error', '-y',
    '-i', path.join(build, 'base.mp4'),
    '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'png', '-i', '-',
    '-i', mix,
    '-filter_complex', '[0:v][1:v]overlay=format=auto' + (grain ? `,noise=alls=${grain}:allf=t` : '') + ',format=yuv420p[v]',
    '-map', '[v]', '-map', '2:a', '-t', (frames / FPS).toFixed(4),
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-maxrate', '16M', '-bufsize', '32M', '-profile:v', 'high', '-r', String(FPS),
    '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out,
  ], { stdio: ['pipe', 'inherit', 'inherit'] });

  const canvas = await page.$('canvas');
  for (let f = 0; f < frames; f++) {
    await page.evaluate(t => window.render(t), f / FPS);
    const png = await canvas.screenshot({ omitBackground: true });
    if (!ff.stdin.write(png)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 150 === 0) console.log(`quadro ${f}/${frames}`);
  }
  ff.stdin.end();
  await browser.close();
  await new Promise((res, rej) => ff.on('close', c => (c === 0 ? res() : rej(new Error('ffmpeg ' + c)))));
  console.log('pronto:', out);
})();

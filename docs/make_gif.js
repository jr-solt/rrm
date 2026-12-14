// Regenerates docs/flow-reactor.gif: art/grayscott.html, Flow reactor preset, well-mixed (not spatial).
// Needs Node with Playwright (Chromium) and ffmpeg.  Run:  node docs/make_gif.js
const { chromium } = require('playwright');
const fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process');

const WARM = 60, FRAMES = 120, EVERY = 2;   // 60 warm-up frames, then 120 frames at 15 fps ≈ real time
(async () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'rrm-gif-'));
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1400, height: 1000 } });
  await p.goto('file://' + path.resolve(__dirname, '../art/grayscott.html'));
  await p.waitForFunction(() => typeof outImg !== 'undefined' && outImg);
  await p.evaluate(() => { noLoop(); params.spatial = false; preset('flow'); });
  const step = n => p.evaluate(n => {          // fixed 33 ms per frame
    for (let i = 0; i < n; i++) { window.deltaTime = 33; window.frameCount++; draw(); }
  }, n);
  await step(WARM);
  for (let i = 0; i < FRAMES; i++) {
    await step(EVERY);
    const url = await p.evaluate(() => document.querySelector('#canvas-container canvas').toDataURL('image/png'));
    fs.writeFileSync(path.join(tmp, `f${String(i).padStart(4, '0')}.png`), Buffer.from(url.split(',')[1], 'base64'));
  }
  await b.close();
  execFileSync('ffmpeg', ['-loglevel', 'error', '-y', '-framerate', '15', '-i', path.join(tmp, 'f%04d.png'),
    '-vf', 'scale=480:480:flags=lanczos,split[a][b];[a]palettegen=max_colors=16[p];[b][p]paletteuse=dither=none',
    '-loop', '0', path.resolve(__dirname, 'flow-reactor.gif')]);
  fs.rmSync(tmp, { recursive: true });
})();

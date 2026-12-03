// shorts.html을 프레임 단위로 렌더링해 원본 오디오와 합친다.
// 사용법: node tools/shorts/render.js [출력.mp4] [시작초] [끝초]
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const ROOT = path.resolve(__dirname, '../..');
const OUT = process.argv[2] || path.join(ROOT, 'assets/works/03/shorts.mp4');
const T0 = parseFloat(process.argv[3] || '0'), T1 = parseFloat(process.argv[4] || '30');
const FPS = 30;
(async () => {
  const browser = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('pageerror', e => console.error('page error', e));
  await page.goto('file://' + path.join(__dirname, 'shorts.html'));
  await page.evaluate(() => window.ready);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-',
    '-ss', String(T0), '-i', path.join(ROOT, 'assets/works/03/original-16x9/video.mp4'), '-map', '0:v', '-map', '1:a',
    '-t', String(T1 - T0), '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p',
    '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', OUT], { stdio: ['pipe', 'inherit', 'inherit'] });
  const n = Math.round((T1 - T0) * FPS);
  for (let i = 0; i < n; i++) {
    const t = T0 + i / FPS;
    await page.evaluate(t => window.render(t), t);
    const buf = await page.screenshot({ type: 'png' });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 90 === 0) process.stderr.write(`frame ${i}/${n}\n`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  await browser.close();
  console.log(OUT);
})();

// 포트폴리오 PDF 출력: node tools/portfolio/render.js [out.pdf] [미리보기 PNG 폴더]
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

(async () => {
  const out = process.argv[2] || path.join(__dirname, 'dist', '윤동현_포트폴리오.pdf');
  fs.mkdirSync(path.dirname(out), { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.goto('file://' + path.join(__dirname, 'portfolio.html'), { waitUntil: 'networkidle' });
  await p.evaluate(() => document.fonts.ready);
  const shots = process.argv[3];
  if (shots) {
    const pages = await p.$$('.page');
    for (let i = 0; i < pages.length; i++) {
      await pages[i].screenshot({ path: path.join(shots, 'pf_' + String(i + 1).padStart(2, '0') + '.png') });
    }
  }
  await p.pdf({ path: out, width: '1920px', height: '1080px', printBackground: true, preferCSSPageSize: true });
  await b.close();
  console.log(out, (fs.statSync(out).size / 1e6).toFixed(1) + 'MB');
})();

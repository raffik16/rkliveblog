// Render the Queso Shower mascot and logo from mascot.html.
// usage: node render.cjs <outdir>
// Writes PNGs and mascot.svg. The JPGs are made from the PNGs with ffmpeg (see README.md).
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const out = process.argv[2] || 'out';
const page_url = 'file://' + path.join(__dirname, 'mascot.html');
const jobs = [
  { q: 'kind=mark', w: 1000, h: 1000, dsf: 3, file: 'mascot.png', svg: 'mascot.svg' },
  { q: 'kind=avatar&bg=dark', w: 1000, h: 1000, dsf: 2, file: 'profile-picture.png' },
  { q: 'kind=lockup', w: 1000, h: 1250, dsf: 3, file: 'logo.png' },
  { q: 'kind=lockup&bg=dark', w: 1000, h: 1250, dsf: 2, file: 'logo-dark.png' },
];

(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  for (const j of jobs) {
    const ctx = await browser.newContext({ viewport: { width: j.w, height: j.h }, deviceScaleFactor: j.dsf });
    const page = await ctx.newPage();
    const errs = [];
    page.on('console', m => m.type() === 'error' && errs.push(m.text()));
    page.on('pageerror', e => errs.push(String(e)));
    await page.goto(`${page_url}?${j.q}`);
    await page.waitForSelector('body[data-ready]');
    const fonts = await page.evaluate(() => [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family + ' ' + f.weight));
    await (await page.$('#out')).screenshot({ path: path.join(out, j.file), omitBackground: true });
    if (j.svg) {
      const svg = await page.evaluate(() => new XMLSerializer().serializeToString(document.getElementById('out')));
      fs.writeFileSync(path.join(out, j.svg), '<?xml version="1.0" encoding="UTF-8"?>\n' + svg + '\n');
    }
    console.log(j.file, 'fonts:', [...new Set(fonts)].join(', ') || 'none', errs.length ? 'ERR ' + errs.join(' | ') : '');
    await ctx.close();
  }
  await browser.close();
})();

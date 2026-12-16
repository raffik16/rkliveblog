// Render the Never Looked Better artwork from art.html to PNG.
// usage: node render.cjs <outdir>
const { chromium } = require('playwright');
const path = require('path');

const out = process.argv[2] || 'out';
const page_url = 'file://' + path.join(__dirname, 'art.html');
const jobs = [
  { kind: 'cover', w: 1000, h: 1000, dsf: 3, file: 'cover.png' },
  { kind: 'header', w: 1240, h: 260, dsf: 2, file: 'header.png' },
  { kind: 'avatar', w: 500, h: 500, dsf: 2, file: 'avatar.png' },
  ...[0, 1, 2, 3, 4, 5, 6].map(i => ({ kind: 'track', i, w: 1000, h: 1000, dsf: 3, file: `track-0${i + 1}.png` })),
];

(async () => {
  const browser = await chromium.launch();
  for (const j of jobs) {
    const ctx = await browser.newContext({ viewport: { width: j.w, height: j.h }, deviceScaleFactor: j.dsf });
    const page = await ctx.newPage();
    const errs = [];
    page.on('console', m => m.type() === 'error' && errs.push(m.text()));
    page.on('pageerror', e => errs.push(String(e)));
    await page.goto(`${page_url}?kind=${j.kind}&i=${j.i ?? 0}`);
    await page.waitForSelector('body[data-ready]');
    const fonts = await page.evaluate(() => [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family + ' ' + f.weight));
    await page.screenshot({ path: path.join(out, j.file), clip: { x: 0, y: 0, width: j.w, height: j.h } });
    console.log(j.file, 'fonts:', [...new Set(fonts)].join(', ') || 'NONE', errs.length ? 'ERR ' + errs.join(' | ') : '');
    await ctx.close();
  }
  await browser.close();
})();

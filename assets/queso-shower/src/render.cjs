// Render the Queso Shower identity from the SVGs build.py wrote.
// usage: node render.cjs <build_dir> <deliver_dir>
// Writes PNGs of every logo file, the profile picture, the SoundCloud header, app icons and favicons,
// and the identity guide (brand.html) as a PDF and a PNG.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const build = path.resolve(process.argv[2]);
const out = path.resolve(process.argv[3]);
const geo = JSON.parse(fs.readFileSync(path.join(build, 'geometry.json'), 'utf8'));
const page_url = 'file://' + path.join(__dirname, 'brand.html');
const svgData = f => 'data:image/svg+xml;base64,' + fs.readFileSync(f).toString('base64');
const dir = (...p) => { const d = path.join(out, ...p); fs.mkdirSync(d, { recursive: true }); return d; };

(async () => {
  const browser = await chromium.launch();
  const errs = [];
  const open = async (w, h, dsf) => {
    const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: dsf });
    const page = await ctx.newPage();
    page.on('pageerror', e => errs.push(String(e)));
    page.on('console', m => m.type() === 'error' && errs.push(m.text()));
    await page.addInitScript(g => { window.GEO = g; }, geo);
    return { ctx, page };
  };

  // every SVG as a transparent PNG: symbols 2048 px square, the rest 3000 px wide
  const svgDir = path.join(build, 'svg');
  const svgOut = dir('Logo', 'SVG'), pngOut = dir('Logo', 'PNG');
  {
    const { ctx, page } = await open(1600, 1600, 2);
    for (const f of fs.readdirSync(svgDir).filter(f => f.endsWith('.svg')).sort()) {
      fs.copyFileSync(path.join(svgDir, f), path.join(svgOut, f));
      const css = f.startsWith('symbol-sm') ? 256 : f.startsWith('symbol') ? 1024 : 1500;
      await page.setContent(`<body style="margin:0;background:transparent"><img id="i" src="${svgData(path.join(svgDir, f))}" style="display:block;width:${css}px"></body>`);
      await page.waitForFunction(() => document.getElementById('i').complete);
      await (await page.$('#i')).screenshot({ path: path.join(pngOut, f.replace('.svg', '.png')), omitBackground: true });
    }
    await ctx.close();
  }

  // profile picture (2000 px JPG) and app icons, from brand.html
  {
    const { ctx, page } = await open(1000, 1000, 2);
    await page.goto(`${page_url}?dir=${encodeURIComponent(build)}&mode=avatar`);
    await page.waitForSelector('body[data-ready]');
    await (await page.$('#out')).screenshot({ path: path.join(out, 'Profile picture.jpg'), type: 'jpeg', quality: 92 });
    await ctx.close();
  }
  // SoundCloud header, 2480 x 520 (SoundCloud and Instagram both cap images at 2 MB)
  {
    const { ctx, page } = await open(1240, 260, 2);
    await page.goto(`${page_url}?dir=${encodeURIComponent(build)}&mode=header`);
    await page.waitForSelector('body[data-ready]');
    await (await page.$('#out')).screenshot({ path: path.join(out, 'SoundCloud header.jpg'), type: 'jpeg', quality: 92 });
    await ctx.close();
  }
  for (const f of ['Profile picture.jpg', 'SoundCloud header.jpg'])
    if (fs.statSync(path.join(out, f)).size > 2e6) throw new Error(`${f} is over 2 MB`);
  const icons = dir('Icons');
  for (const [n, file] of [[180, 'apple-touch-icon.png'], [192, 'icon-192.png'], [512, 'icon-512.png']]) {
    const { ctx, page } = await open(n, n, 1);
    await page.goto(`${page_url}?dir=${encodeURIComponent(build)}&mode=icon&size=${n}`);
    await page.waitForSelector('body[data-ready]');
    await (await page.$('#out')).screenshot({ path: path.join(icons, file) });
    await ctx.close();
  }
  // favicons: the small-size symbol, transparent
  fs.copyFileSync(path.join(svgDir, 'symbol-sm-colour.svg'), path.join(icons, 'favicon.svg'));
  for (const n of [16, 32, 48]) {
    const { ctx, page } = await open(n, n, 1);
    await page.setContent(`<body style="margin:0"><img id="i" src="${svgData(path.join(svgDir, 'symbol-sm-colour.svg'))}" style="display:block;width:${n}px;height:${n}px"></body>`);
    await page.waitForFunction(() => document.getElementById('i').complete);
    await page.screenshot({ path: path.join(icons, `favicon-${n}.png`), omitBackground: true });
    await ctx.close();
  }

  // the identity guide
  {
    const { ctx, page } = await open(1600, 1200, 1);
    await page.goto(`${page_url}?dir=${encodeURIComponent(build)}&mode=sheet`);
    await page.waitForSelector('body[data-ready]');
    const h = await page.evaluate(() => document.getElementById('out').getBoundingClientRect().height);
    await page.pdf({ path: path.join(out, 'Queso Shower identity guide.pdf'), width: '1600px', height: `${Math.ceil(h)}px`, printBackground: true, pageRanges: '1' });
    await page.screenshot({ path: path.join(build, 'guide.png'), fullPage: true });
    const fonts = await page.evaluate(() => [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family + ' ' + f.weight));
    console.log('guide', Math.ceil(h), 'px tall; fonts:', [...new Set(fonts)].join(', '));
    await ctx.close();
  }
  await browser.close();
  console.log(errs.length ? 'ERRORS ' + errs.join(' | ') : 'no page errors');
})();

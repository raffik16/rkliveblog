// Stills of a video page at chosen moments, to check every scene before rendering the whole video.
// usage: node stills.cjs <page.html> <out dir> [--data NAME=file.json ...] [--query key=value ...] t1 t2 ...
//   --data   sets window.NAME to the JSON before the page loads (Burrata: --data Q=burrata.json --data ITALY=italy.json)
//   --query  adds to the page's URL (--query cut=hook)
// Writes one 540 x 960 PNG per time (half size, enough to read every word) as t0012.50.png, and prints the page's
// errors, if any. The page must set body[data-ready] when it can draw, and draw any moment with window.frame(t).
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');

(async () => {
  const args = process.argv.slice(2);
  const [page_, out] = args.splice(0, 2);
  if (!page_ || !out) { console.log('usage: node stills.cjs <page.html> <out dir> [--data NAME=file.json] [--query k=v] t1 t2 ...'); process.exit(1); }
  const data = {}, query = new URLSearchParams(), times = [];
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--data') { const [k, f] = args[++i].split('='); data[k] = JSON.parse(fs.readFileSync(f, 'utf8')); }
    else if (args[i] === '--query') { const [k, v] = args[++i].split('='); query.set(k, v); }
    else times.push(+args[i]);
  }
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 0.5 });
  const errs = [];
  page.on('pageerror', e => errs.push(String(e)));
  page.on('console', m => m.type() === 'error' && errs.push(m.text()));
  await page.addInitScript(d => Object.assign(window, d), data);
  await page.goto('file://' + path.resolve(page_) + (String(query) ? '?' + query : ''));
  await page.waitForSelector('body[data-ready]', { timeout: 180000 });
  const t0 = Date.now();
  for (const t of times) {
    await page.evaluate(t => window.frame(t), t);
    await page.screenshot({ path: path.join(out, `t${t.toFixed(2).padStart(7, '0')}.png`) });
  }
  console.log(`${times.length} stills in ${out}, ${((Date.now() - t0) / Math.max(1, times.length)).toFixed(0)} ms each; ` +
    (errs.length ? 'page errors: ' + [...new Set(errs)].join(' | ') : 'no page errors'));
  await browser.close();
  process.exit(errs.length ? 1 : 0);
})();

// Render Queso's music video: every frame drawn by queso.html's frame(t), several pages at once, then muxed with
// the song into an H.264/AAC MP4 (../../queso-shower/launch/mux.cjs keeps the AAC's true peak under -1 dBTP).
// usage: node render.cjs <data dir> <identity build dir> <out.mp4> [pages=3] [first second] [last second]
//   <data dir> holds queso.json and queso.wav (video_data.py) and map.json (map.cjs)
const { chromium } = require('playwright');
const fs = require('fs');
const os = require('os');
const path = require('path');
const mux = require('../../queso-shower/launch/mux.cjs');

const [data, id, out, pages = '3', from = '0', to] = process.argv.slice(2);
const read = f => JSON.parse(fs.readFileSync(path.join(data, f), 'utf8'));
const Q = read('queso.json'), MAP = read('map.json');
const url = 'file://' + path.join(__dirname, 'queso.html') + '?id=' + encodeURIComponent(path.resolve(id));

(async () => {
  const browser = await chromium.launch();
  const frames = fs.mkdtempSync(path.join(os.tmpdir(), 'queso-frames-'));
  const first = Math.round(+from * Q.fps), lastF = Math.ceil((to ? +to : Q.duration) * Q.fps);
  const n = lastF - first, P = Math.max(1, +pages), chunk = Math.ceil(n / P), errs = [];
  const t0 = Date.now();
  await Promise.all([...Array(P)].map(async (_, w) => {
    const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
    page.on('pageerror', e => errs.push(String(e)));
    page.on('console', m => m.type() === 'error' && errs.push(m.text()));
    await page.addInitScript(([q, m]) => { window.Q = q; window.MAP = m; }, [Q, MAP]);
    await page.goto(url);
    await page.waitForSelector('body[data-ready]', { timeout: 180000 });
    for (let i = first + w * chunk; i < Math.min(lastF, first + (w + 1) * chunk); i++) {
      await page.evaluate(t => window.frame(t), i / Q.fps);
      await page.screenshot({ path: path.join(frames, String(i - first).padStart(5, '0') + '.jpg'), type: 'jpeg', quality: 93 });
      if (w === 0 && (i - first) % 300 === 0) console.log(`frame ${i - first} of ${chunk} (page 1 of ${P}), ${((Date.now() - t0) / 1000).toFixed(0)} s`);
    }
    await page.close();
  }));
  await browser.close();
  let wav = path.join(data, 'queso.wav');
  if (first || to) {                                     // a test range: cut the audio to match
    wav = path.join(frames, 'cut.wav');
    require('child_process').execFileSync('ffmpeg', ['-v', 'error', '-y', '-ss', String(first / Q.fps), '-t', String(n / Q.fps), '-i', path.join(data, 'queso.wav'), wav]);
  }
  const m = mux(path.join(frames, '%05d.jpg'), Q.fps, wav, out);
  console.log(`${path.basename(out)}: ${n} frames in ${((Date.now() - t0) / 1000).toFixed(0)} s, audio ${m.gain.toFixed(1)} dB, true peak ${m.peak} dBTP`);
  console.log(errs.length ? 'ERRORS ' + [...new Set(errs)].join(' | ') : 'no page errors');
  fs.rmSync(frames, { recursive: true, force: true });
})();

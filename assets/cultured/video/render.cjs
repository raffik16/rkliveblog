// Render Burrata's TikTok video: every frame drawn by burrata.html's frame(t), several pages at once, then muxed with
// the song into an H.264/AAC MP4 (../../queso-shower/launch/mux.cjs keeps the AAC's true peak under -1 dBTP).
// usage: node render.cjs <data dir> <out.mp4> [pages=3] [first second] [last second] [cut]
//   <data dir> holds burrata.json and burrata.wav (video_data.py) and italy.json (italy.cjs)
//   cut: 'hook' draws the 30-second cut's title card (use it with first and last second)
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');
const mux = require('../../queso-shower/launch/mux.cjs');

const [data, out, pages = '3', from = '0', to, cut] = process.argv.slice(2);
const read = f => JSON.parse(fs.readFileSync(path.join(data, f), 'utf8'));
const Q = read('burrata.json'), IT = read('italy.json');
const url = 'file://' + path.join(__dirname, 'burrata.html') + (cut ? '?cut=' + cut : '');

(async () => {
  const browser = await chromium.launch();
  const frames = fs.mkdtempSync(path.join(os.tmpdir(), 'burrata-frames-'));
  const first = Math.round(+from * Q.fps), lastF = Math.ceil((to ? +to : Q.duration) * Q.fps);
  const n = lastF - first, P = Math.max(1, +pages), chunk = Math.ceil(n / P), errs = [];
  const t0 = Date.now();
  await Promise.all([...Array(P)].map(async (_, w) => {
    const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
    page.on('pageerror', e => errs.push(String(e)));
    page.on('console', m => m.type() === 'error' && errs.push(m.text()));
    await page.addInitScript(([q, m]) => { window.Q = q; window.ITALY = m; }, [Q, IT]);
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
  let wav = path.join(data, 'burrata.wav');
  if (first || to) {                                     // a cut: the audio to match, with 10 ms in and 40 ms out so nothing clicks
    wav = path.join(frames, 'cut.wav');
    const d = n / Q.fps;
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-ss', String(first / Q.fps), '-t', String(d), '-i', path.join(data, 'burrata.wav'),
      '-af', `afade=t=in:d=0.01,afade=t=out:st=${(d - 0.04).toFixed(3)}:d=0.04`, wav]);
  }
  const master = path.join(frames, 'master.mp4');
  const m = mux(path.join(frames, '%05d.jpg'), Q.fps, wav, master);
  // the file to upload: the video capped at 3.5 Mbit/s (the grid and the lasers would take 9 at the master's quality,
  // and a phone upload wants it under 70 MB; TikTok re-encodes to well under that anyway). The audio is copied.
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', master, '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-maxrate', '3500k',
    '-bufsize', '7000k', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level', '4.2', '-r', String(Q.fps), '-c:a', 'copy',
    '-movflags', '+faststart', out]);
  console.log(`${path.basename(out)}: ${n} frames in ${((Date.now() - t0) / 1000).toFixed(0)} s, audio ${m.gain.toFixed(1)} dB, true peak ${m.peak} dBTP`);
  console.log(errs.length ? 'ERRORS ' + [...new Set(errs)].join(' | ') : 'no page errors');
  fs.rmSync(frames, { recursive: true, force: true });
})();

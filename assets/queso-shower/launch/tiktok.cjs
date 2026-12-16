// Render the TikTok launch: the Bite Size video in TikTok's layout, the hello photo slides at 9:16,
// and "Never Looked Better in 30 seconds".
// usage: python3 reel_audio.py ... <reel dir>; python3 medley_audio.py <release dir> <medley dir>   (first)
//        node tiktok.cjs <identity build dir> <album art PNG dir> <reel dir> <medley dir> <out dir>
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const [build, artDir, reelDir, medleyDir, out] = process.argv.slice(2).map(p => path.resolve(p));
const read = f => JSON.parse(fs.readFileSync(f, 'utf8'));
const geo = read(path.join(build, 'geometry.json'));
const reel = read(path.join(reelDir, 'reel.json'));
const medley = read(path.join(medleyDir, 'medley.json'));
const url = (page, q) => 'file://' + path.join(__dirname, page) + '?' + new URLSearchParams(q);
const dir = (...p) => { const d = path.join(out, ...p); fs.mkdirSync(d, { recursive: true }); return d; };

(async () => {
  const browser = await chromium.launch();
  const errs = [];
  const open = async () => {
    const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
    page.on('pageerror', e => errs.push(String(e)));
    page.on('console', m => m.type() === 'error' && errs.push(m.text()));
    await page.addInitScript(([g, r, m]) => { window.GEO = g; window.REEL = r; window.MEDLEY = m; }, [geo, reel, medley]);
    return page;
  };
  const work = fs.mkdtempSync(path.join(os.tmpdir(), 'qs-tiktok-'));

  // photo mode: the hello slides at 9:16
  const hello = dir("2 Who's behind the shades (post second)");
  for (const i of [1, 2, 3]) {
    const page = await open();
    await page.goto(url('posts.html', { dir: build, art: artDir, post: `tt-hello-${i}` }));
    await page.waitForSelector('body[data-ready]');
    await page.screenshot({ path: path.join(hello, `${i}.jpg`), type: 'jpeg', quality: 93 });
    await page.close();
  }

  // a video: every frame drawn by the page's frame(t), then muxed with its audio
  async function video(pageUrl, data, wav, file) {
    const frames = fs.mkdtempSync(path.join(work, 'frames-'));
    const page = await open();
    await page.goto(pageUrl);
    await page.waitForSelector('body[data-ready]');
    const n = Math.ceil(data.duration * data.fps);
    for (let i = 0; i < n; i++) {
      await page.evaluate(t => window.frame(t), i / data.fps);
      await page.screenshot({ path: path.join(frames, String(i).padStart(4, '0') + '.jpg'), type: 'jpeg', quality: 95 });
    }
    await page.close();
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(data.fps), '-i', path.join(frames, '%04d.jpg'),
      '-i', wav, '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
      '-level', '4.2', '-r', String(data.fps), '-c:a', 'aac', '-b:a', '256k', '-ar', '48000',
      '-movflags', '+faststart', '-shortest', file]);
    console.log(path.basename(file), n, 'frames');
  }
  await video(url('reel.html', { dir: build, layout: 'tiktok' }), reel, path.join(reelDir, 'reel.wav'),
    path.join(dir('1 Bite Size (post first)'), 'Bite Size.mp4'));
  await video(url('medley.html', { dir: build, art: artDir }), medley, path.join(medleyDir, 'medley.wav'),
    path.join(dir('3 The album in 30 seconds (post third)'), 'Never Looked Better in 30 seconds.mp4'));

  await browser.close();
  fs.rmSync(work, { recursive: true, force: true });
  console.log(errs.length ? 'ERRORS ' + errs.join(' | ') : 'no page errors');
})();

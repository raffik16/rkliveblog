// Render the Instagram launch: two carousels, the reel and its cover, and a preview of the grid.
// usage: python3 reel_audio.py ... <reel dir>        (first: the reel's audio and timing)
//        node render.cjs <identity build dir> <album art PNG dir> <reel dir> <out dir>
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const [build, artDir, reelDir, out] = process.argv.slice(2).map(p => path.resolve(p));
const geo = JSON.parse(fs.readFileSync(path.join(build, 'geometry.json'), 'utf8'));
const reel = JSON.parse(fs.readFileSync(path.join(reelDir, 'reel.json'), 'utf8'));
const url = (page, q) => 'file://' + path.join(__dirname, page) + '?' + new URLSearchParams(q);
const dir = (...p) => { const d = path.join(out, ...p); fs.mkdirSync(d, { recursive: true }); return d; };
const HELLO = '1 Hello (post first)', REEL = '2 Reel (post second)', ALBUM = '3 Album (post third)';

(async () => {
  const browser = await chromium.launch();
  const errs = [];
  const open = async (w, h) => {
    const page = await browser.newPage({ viewport: { width: w, height: h } });
    page.on('pageerror', e => errs.push(String(e)));
    page.on('console', m => m.type() === 'error' && errs.push(m.text()));
    await page.addInitScript(([g, r]) => { window.GEO = g; window.REEL = r; }, [geo, reel]);
    return page;
  };
  const work = fs.mkdtempSync(path.join(os.tmpdir(), 'qs-launch-'));

  // stills: 1080 x 1440 posts, 1080 x 1920 reel cover
  const stills = [['intro-1', HELLO, '1.jpg'], ['intro-2', HELLO, '2.jpg'], ['intro-3', HELLO, '3.jpg'],
    ['album-1', ALBUM, '1.jpg'], ['album-2', ALBUM, '2.jpg'], ['album-3', ALBUM, '3.jpg'], ['reel-cover', REEL, 'Reel cover.jpg']];
  for (const [post, folder, file] of stills) {
    const page = await open(1080, post === 'reel-cover' ? 1920 : 1440);
    await page.goto(url('posts.html', { dir: build, art: artDir, post }));
    await page.waitForSelector('body[data-ready]');
    await page.screenshot({ path: path.join(work, post + '.png') });
    await page.screenshot({ path: path.join(dir(folder), file), type: 'jpeg', quality: 93 });
    await page.close();
  }
  // the grid preview, from the stills
  {
    const page = await open(1080, 400);
    await page.goto(url('posts.html', { dir: build, art: artDir, post: 'grid', tiles: work }));
    await page.waitForSelector('body[data-ready]');
    await (await page.$('#out')).screenshot({ path: path.join(out, 'Grid preview.png') });
    await page.close();
  }

  // the reel, one frame at a time, then muxed with its audio
  const frames = path.join(work, 'frames'); fs.mkdirSync(frames);
  const page = await open(1080, 1920);
  await page.goto(url('reel.html', { dir: build }));
  await page.waitForSelector('body[data-ready]');
  const n = Math.ceil(reel.duration * reel.fps);
  for (let i = 0; i < n; i++) {
    await page.evaluate(t => window.frame(t), i / reel.fps);
    await page.screenshot({ path: path.join(frames, String(i).padStart(4, '0') + '.jpg'), type: 'jpeg', quality: 95 });
  }
  await page.close();
  await browser.close();
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(reel.fps), '-i', path.join(frames, '%04d.jpg'),
    '-i', path.join(reelDir, 'reel.wav'), '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p',
    '-profile:v', 'high', '-level', '4.2', '-r', String(reel.fps), '-c:a', 'aac', '-b:a', '256k', '-ar', '48000',
    '-movflags', '+faststart', '-shortest', path.join(dir(REEL), 'Bite Size reel.mp4')]);
  fs.rmSync(work, { recursive: true, force: true });
  console.log(`${n} frames;`, errs.length ? 'ERRORS ' + errs.join(' | ') : 'no page errors');
})();

// Build quesoshower.com as one self-contained index.html, plus og.jpg for link previews.
// usage: node build.cjs <identity kit dir> <album art PNG dir> <medley dir> <out dir>
//   identity kit: the folder render.cjs (../src) writes, with Logo/SVG
//   medley dir:   what ../launch/medley_audio.py writes (medley.wav, medley.json)
const { chromium } = require('playwright');
const { execFileSync, spawnSync } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const [kit, artDir, medleyDir, out] = process.argv.slice(2).map(p => path.resolve(p));
fs.mkdirSync(out, { recursive: true });
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'qs-site-'));
const svgFile = n => fs.readFileSync(path.join(kit, 'Logo', 'SVG', n + '.svg'), 'utf8').trim();
const inline = (n, attrs = '') => svgFile(n).replace(/^<svg([^>]*?) width="[\d.]+" height="[\d.]+"/, `<svg$1 ${attrs}`);
const b64 = f => fs.readFileSync(f).toString('base64');

// the album, as the page tells it; the sky is each song's colour, darkened so white text still reads
const TRACKS = [
  ['Fri 5:59 pm', 'Out of Office', 'tech house', '#b5582f'], ['Fri 7:40 pm', 'Golden Hour', 'moombahton', '#b8452f'],
  ['Fri 11:20 pm', 'Plus One', 'UK garage', '#5a1636'], ['Sat 12:40 am', 'Can’t Hear You', 'drum & bass', '#2c0a1d'],
  ['Sat 2:00 am', 'Bite Size', 'dubstep', '#3a0d2a'], ['Sat 4:30 am', 'Don’t Let It End', 'acid techno', '#3d1230'],
  ['Sat 6:10 am', 'Say It Back', '2-step', '#b8523f'],
];

function truePeak(file) {
  const r = spawnSync('ffmpeg', ['-hide_banner', '-i', file, '-af', 'ebur128=peak=true', '-f', 'null', '-'], { encoding: 'utf8' });
  return +[...r.stderr.matchAll(/Peak:\s+(-?[\d.]+) dBFS/g)].pop()[1];
}

(async () => {
  // the 30-second preview as MP3, with enough headroom that the encode doesn't clip (under -1 dBTP)
  const mp3 = path.join(tmp, 'preview.mp3');
  let gain = -2.0, peak;
  for (let pass = 0; pass < 3; pass++) {
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', path.join(medleyDir, 'medley.wav'), '-af', `volume=${gain.toFixed(2)}dB`,
      '-c:a', 'libmp3lame', '-b:a', '112k', '-ar', '44100', mp3]);
    peak = truePeak(mp3);
    if (peak <= -1.0) break;
    gain -= peak + 1.1;
  }
  // the cover, small enough to inline
  const cover = path.join(tmp, 'cover.jpg');
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', path.join(artDir, 'cover.png'), '-vf', 'scale=720:-1:flags=lanczos', '-q:v', '4', cover]);

  const medley = JSON.parse(fs.readFileSync(path.join(medleyDir, 'medley.json'), 'utf8'));
  const segs = medley.segments.map((s, i) => ({ start: s.start, end: s.end, when: TRACKS[i][0], title: TRACKS[i][1], style: TRACKS[i][2], sky: TRACKS[i][3] }));

  let html = fs.readFileSync(path.join(__dirname, 'template.html'), 'utf8');
  const dripBox = svgFile('drip-edge-colour').match(/viewBox="([^"]+)"/)[1];
  const fill = {
    FAVICON: 'data:image/svg+xml;base64,' + Buffer.from(svgFile('symbol-sm-colour')).toString('base64'),
    // the drip edge is drawn once and used three times
    DRIP_DEF: svgFile('drip-edge-colour').replace(/^<svg[^>]*viewBox="([^"]+)"[^>]*>/, '<svg width="0" height="0" style="position:absolute" aria-hidden="true"><symbol id="drip" viewBox="$1">').replace(/<\/svg>$/, '</symbol></svg>'),
    DRIP_USE: `<svg viewBox="${dripBox}" aria-hidden="true" focusable="false"><use href="#drip"/></svg>`,
    DRIP_USE_M: `<svg class="m" viewBox="${dripBox}" aria-hidden="true" focusable="false"><use href="#drip"/></svg>`,
    SYMBOL: inline('symbol-colour', 'aria-hidden="true" focusable="false"'),
    WORDMARK: inline('wordmark-queso', 'aria-hidden="true" focusable="false"'),
    BAR: TRACKS.map(() => '<i></i>').join(''),
    TRACKS: TRACKS.map(([w, n, g]) => `<li><span class="t">${w}</span><span class="n">${n}</span><span class="g">${g}</span></li>`).join(''),
    COVER: 'data:image/jpeg;base64,' + b64(cover),
    SEGMENTS: JSON.stringify(segs),
    PREVIEW: 'data:audio/mpeg;base64,' + b64(mp3),
  };
  for (const [k, v] of Object.entries(fill)) {
    if (!html.includes(`{{${k}}}`)) throw new Error('template has no ' + k);
    html = html.split(`{{${k}}}`).join(v);
  }
  fs.writeFileSync(path.join(out, 'index.html'), html);

  // og.jpg: what a link to the site looks like in messages and feeds
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 630 } });
  await page.setContent(`<!DOCTYPE html><html><head>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@700&display=swap" rel="stylesheet">
    <style>body{margin:0}#o{position:relative;width:1200px;height:630px;overflow:hidden;
      background:radial-gradient(ellipse 80% 90% at 30% 40%,#4a1a78 0%,#2a0f4a 55%,#12051f 100%)}
      svg{position:absolute;display:block}</style></head><body><div id="o">
    <div style="position:absolute;left:-900px;top:0;width:2480px">${inline('drip-edge-colour', 'style="position:static;width:2480px;height:auto"')}</div>
    <div style="position:absolute;left:40px;top:110px;width:470px">${inline('symbol-colour', 'style="position:static;width:470px;height:auto"')}</div>
    <div style="position:absolute;left:520px;top:300px;width:640px">${inline('wordmark-queso', 'style="position:static;width:640px;height:auto"')}</div>
    <div style="position:absolute;left:560px;top:430px;font:700 24px Inter;letter-spacing:.2em;color:#fff;opacity:.85">MASKED DJ · QUESOSHOWER.COM</div>
    </div></body></html>`);
  await page.evaluate(() => document.fonts.ready);
  await (await page.$('#o')).screenshot({ path: path.join(out, 'og.jpg'), type: 'jpeg', quality: 88 });
  await browser.close();
  fs.rmSync(tmp, { recursive: true, force: true });
  const kb = f => (fs.statSync(path.join(out, f)).size / 1024).toFixed(0) + ' KB';
  console.log(`index.html ${kb('index.html')} (preview ${gain.toFixed(1)} dB, ${peak} dBTP), og.jpg ${kb('og.jpg')}`);
})();

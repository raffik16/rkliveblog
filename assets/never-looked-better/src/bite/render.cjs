// Render Bite Size, the song /drop plays live, offline: the same engine (app/drop/engine) in Chromium's
// OfflineAudioContext, through the song's own master, written as a 32-bit float WAV.
// usage: node bite/render.cjs <out.wav>      (from assets/never-looked-better/src)
const { chromium } = require('playwright')
const esbuild = require('esbuild')
const fs = require('node:fs')
const os = require('node:os')
const path = require('node:path')

;(async () => {
  const out = path.resolve(process.argv[2] || 'bite-size.instrumental.wav')
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'bite-'))
  esbuild.buildSync({
    entryPoints: [path.join(__dirname, 'harness.mts')],
    bundle: true,
    format: 'iife',
    outfile: path.join(dir, 'harness.js'),
    logLevel: 'warning',
  })
  fs.writeFileSync(path.join(dir, 'index.html'), '<!doctype html><script src="harness.js"></script>')
  const browser = await chromium.launch()
  const page = await browser.newPage()
  page.on('pageerror', (e) => console.log('[pageerror]', e.message))
  await page.goto('file://' + path.join(dir, 'index.html'))
  const r = await page.evaluate(() => window.run(0, 16, [], true))
  fs.writeFileSync(out, Buffer.from(r.wav, 'base64'))
  console.log(`${out}: ${r.duration.toFixed(1)} s, rendered in ${(r.ms.total / 1000).toFixed(1)} s, NaN ${r.nan}`)
  for (const b of r.blocks) console.log(String(b.block).padStart(2), b.name.padEnd(7), 'peak', b.peak.toFixed(3), 'rms', b.rmsDb, 'dB')
  await browser.close()
  fs.rmSync(dir, { recursive: true, force: true })
})()

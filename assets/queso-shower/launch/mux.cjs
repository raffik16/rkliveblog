// Mux rendered frames with their audio into an H.264/AAC MP4 for Instagram and TikTok.
// The masters are dense and loud, and AAC overshoots them by 1.5-3 dB, which a phone then clips.
// So: encode, measure the decoded true peak, and if it's above -1 dBTP, lower the gain by exactly the excess
// and encode again. The apps normalise loudness anyway, so the small drop in level costs nothing.
const { execFileSync, spawnSync } = require('child_process');

const CEILING = -1.0;

function truePeak(file) {
  const r = spawnSync('ffmpeg', ['-hide_banner', '-i', file, '-af', 'ebur128=peak=true', '-f', 'null', '-'], { encoding: 'utf8' });
  const m = [...r.stderr.matchAll(/Peak:\s+(-?[\d.]+) dBFS/g)].pop();
  return m ? +m[1] : 0;
}

module.exports = function mux(frames, fps, wav, out) {
  let gain = -1.5, peak = 0;
  for (let pass = 0; pass < 3; pass++) {
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(fps), '-i', frames, '-i', wav,
      '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level', '4.2',
      '-r', String(fps), '-af', `volume=${gain.toFixed(2)}dB`, '-c:a', 'aac', '-b:a', '256k', '-ar', '48000',
      '-movflags', '+faststart', '-shortest', out]);
    peak = truePeak(out);
    if (peak <= CEILING) break;
    gain -= peak - CEILING + 0.1;
  }
  return { gain, peak };
};

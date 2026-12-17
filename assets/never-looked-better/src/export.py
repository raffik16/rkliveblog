"""Release files for the rendered songs (songs.py writes the masters, premasters and, with NLB_STEMS, the stems).

python3 -I export.py [names]    reads $NLB_SONGS, writes $NLB_SONGS/release/ (all songs, or e.g. 05-bite-size)
  NN Title.wav                  24-bit 44.1 kHz master (-1 dBTP)
  NN Title.mp3                  320k CBR, tagged; turned down if the decoded MP3 would pass -0.5 dBTP
  web/NN-name.mp3               192k copy for the album page
  premaster/NN Title.wav        24-bit mix before the master chain, peaks at -6 dBFS, no limiter
  stems/NN Title/*.wav          24-bit stems from bar 1, same length; they sum to the premaster
"""
import os
import re
import subprocess
import sys
import tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib'))
import numpy as np  # noqa: E402
import gb  # noqa: E402
import vt  # noqa: E402

SR = gb.SR
IN = os.environ.get('NLB_SONGS', os.path.join(tempfile.gettempdir(), 'never-looked-better-songs')) + os.sep
STEMS_IN = os.environ.get('NLB_STEMS')
OUT = IN + 'release' + os.sep
TITLES = {'01-out-of-office': (1, 'Out of Office'), '02-golden-hour': (2, 'Golden Hour'), '03-plus-one': (3, 'Plus One'),
          '04-cant-hear-you': (4, "Can't Hear You"), '05-bite-size': (5, 'Bite Size'), '06-dont-let-it-end': (6, "Don't Let It End"), '07-say-it-back': (7, 'Say It Back')}
# the mixer's buses, grouped into the five stems a mix engineer expects
GROUPS = {'Drums': ('kick', 'drums', 'tops'), 'Bass': ('sub', 'bass'), 'Music': ('music', 'mverb', 'lead', 'acid'),
          'Vocals': ('vox', 'vverb', 'vdelay'), 'FX': ('fx', 'amb')}
TAGS = ['-metadata', 'artist=Queso Shower', '-metadata', 'album=Never Looked Better', '-metadata', 'date=2026',
        '-metadata', 'comment=Original music made in code. Vocals generated with ElevenLabs (free plan, non-commercial use).',
        '-id3v2_version', '3']


def wav24(path, y):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le',
                    path], input=np.asarray(y, np.float32).T.copy().tobytes(), check=True)


def measure(path):
    e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true:framelog=quiet', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr.split('Summary')[1]
    return float(re.search(r'I:\s+(-?[\d.]+) LUFS', e).group(1)), float(re.search(r'Peak:\s+(-?[\d.]+) dBFS', e).group(1))


def mp3(src, dst, rate, no, title, tp_max=-0.5):
    """Encode; if the decoded MP3 overshoots tp_max (lossy coding adds inter-sample peaks), turn it down and encode again"""
    gain = 0.0
    for _ in range(3):
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', src, '-af', f'volume={gain:.2f}dB',
                        '-c:a', 'libmp3lame', '-b:a', rate, '-metadata', f'title={title}', '-metadata', f'track={no}/10', *TAGS, dst],
                       check=True)
        lufs, tp = measure(dst)
        if tp <= tp_max:
            return lufs, tp
        gain -= tp - tp_max + 0.1
    return lufs, tp


if __name__ == '__main__':
    for d in ('', 'web', 'premaster', 'stems'):
        os.makedirs(OUT + d, exist_ok=True)
    for name, (no, title) in TITLES.items():
        if not os.path.exists(IN + name + '.wav') or (sys.argv[1:] and name not in sys.argv[1:]):
            continue
        base = f'{no:02d} {title}'
        x = vt.read(IN + name + '.wav', SR, 2)
        env = np.abs(x).max(0)
        end = np.where(env > 10 ** (-60 / 20))[0][-1] + 1          # trim the silent tail, fade the last second
        f = int(1.0 * SR)
        fade = np.linspace(1, 0, f) ** 2

        def cut(y):
            y = y[:, :end].copy()
            y[:, -f:] *= fade
            return y
        x = cut(x)
        wav24(OUT + base + '.wav', x)
        lufs, tp = measure(OUT + base + '.wav')
        l320, t320 = mp3(OUT + base + '.wav', OUT + base + '.mp3', '320k', no, title)
        mp3(OUT + base + '.wav', OUT + 'web/' + name + '.mp3', '192k', no, title)
        line = f'{base:22s} {end / SR // 60:.0f}:{end / SR % 60:04.1f}  WAV {lufs:.1f} LUFS {tp:+.1f} dBTP  MP3 {l320:.1f} LUFS {t320:+.1f} dBTP'
        if os.path.exists(IN + name + '.premaster.wav'):
            pm = cut(vt.read(IN + name + '.premaster.wav', SR, 2))     # songs.py wrote it peaking at -6 dBFS
            wav24(OUT + 'premaster/' + base + '.wav', pm)
            line += f'  premaster {20 * np.log10(np.abs(pm).max()):.1f} dBFS'
            sd = os.path.join(STEMS_IN or '', name)
            if STEMS_IN and os.path.isdir(sd):
                stems = {}
                for g, buses in GROUPS.items():
                    y = np.zeros_like(pm)
                    for b in buses:
                        if os.path.exists(os.path.join(sd, b + '.wav')):
                            z = vt.read(os.path.join(sd, b + '.wav'), SR, 2)[:, :end]
                            y[:, :z.shape[1]] += z
                    y[:, -f:] *= fade
                    if np.abs(y).max() > 0:
                        stems[g] = y
                # the stems get the gain the premaster got, so together they null against it
                total = sum(stems.values())
                k = np.abs(pm).max() / np.abs(total).max()
                os.makedirs(OUT + 'stems/' + base, exist_ok=True)
                for g, y in stems.items():
                    wav24(OUT + f'stems/{base}/{base} - {g}.wav', y * k)
                err = 20 * np.log10(np.abs(total * k - pm).max() / np.abs(pm).max() + 1e-12)
                line += f'  stems null {err:.0f} dB'
        print(line, flush=True)

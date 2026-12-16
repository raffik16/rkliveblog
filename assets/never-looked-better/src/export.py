"""Encode the rendered songs: trim the silent tail, fade the last moment, true-peak-safe limit, tagged MP3."""
import json
import os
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
TITLES = {'01-out-of-office': (1, 'Out of Office'), '02-golden-hour': (2, 'Golden Hour'), '03-plus-one': (3, 'Plus One'),
          '04-cant-hear-you': (4, "Can't Hear You"), '06-dont-let-it-end': (6, "Don't Let It End"), '07-say-it-back': (7, 'Say It Back')}

for name, (no, title) in TITLES.items():
    if not os.path.exists(IN + name + '.wav'):
        continue
    x = vt.read(IN + name + '.wav', SR, 2)
    env = np.abs(x).max(0)
    end = np.where(env > 10 ** (-60 / 20))[0][-1] + 1
    x = x[:, :end].copy()
    f = int(1.0 * SR)
    x[:, -f:] *= np.linspace(1, 0, f) ** 2
    gb.write(IN + '_pre.wav', x)
    out = IN + name + '.mp3'
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', IN + '_pre.wav', '-af',
                    f'aresample=176400:resampler=soxr,alimiter=limit={0.8 if no == 6 else 0.84}:attack=2:release=60:level=disabled,aresample=44100:resampler=soxr',
                    '-c:a', 'libmp3lame', '-b:a', '256k', '-metadata', f'title={title}', '-metadata', 'artist=rkliveblog',
                    '-metadata', 'album=Never Looked Better', '-metadata', f'track={no}/10', '-metadata', 'date=2026',
                    '-metadata', 'comment=Original music made in code. Vocals generated with ElevenLabs (free plan, non-commercial use).',
                    out], check=True)
    m = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', out, '-af', 'ebur128=peak=true:framelog=quiet', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr.split('Summary')[1]
    lufs = m.split('I:')[1].split('LUFS')[0].strip()
    tp = m.split('Peak:')[1].split('dBFS')[0].strip()
    print(f'{name:22s} {x.shape[1] / SR // 60:.0f}:{x.shape[1] / SR % 60:04.1f}  {lufs} LUFS  true peak {tp} dBFS  {os.path.getsize(out) / 1e6:.1f} MB')
os.remove(IN + '_pre.wav')

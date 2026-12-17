"""Hook reel: the nine demos plus the Bite Size excerpt, in album order, one MP3.

Run demos.py first. python3 -I reel.py [bite-size.mp3]; without the Bite Size file its slot is left out.
"""
import os
import subprocess
import sys
import tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib'))
import numpy as np
import gb
import vt

SR = gb.SR
A = os.environ.get('NLB_OUT', os.path.join(tempfile.gettempdir(), 'never-looked-better')) + os.sep
BITE = sys.argv[1] if len(sys.argv) > 1 else None
ORDER = [('Out of Office', A + '01-out-of-office.wav'), ('Golden Hour', A + '02-golden-hour.wav'),
         ('Plus One', A + '03-plus-one.wav'), ("Can't Hear You", A + '04-cant-hear-you.wav'),
         ('Bite Size', None), ("Don't Let It End", A + '06-dont-let-it-end.wav'),
         ('Say It Back', A + '07-say-it-back.wav'), ('Stay for Breakfast', A + '08-stay-for-breakfast.wav'),
         ('Is It Monday Where You Are?', A + '09-monday.wav'), ('Call In Sick', A + '10-call-in-sick.wav')]


def lufs(x):
    gb.write(A + '_m.wav', x)
    out = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', A + '_m.wav', '-af', 'ebur128=framelog=quiet',
                          '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(out.split('Summary')[1].split('I:')[1].split('LUFS')[0])


def trim_tail(x, floor_db=-50):
    env = np.abs(x).max(0)
    above = np.where(env > 10 ** (floor_db / 20))[0]
    return x[:, :above[-1] + 1] if len(above) else x


parts, marks, t = [], [], 0.0
for title, path in ORDER:
    if path is None and not BITE:
        continue
    if path is None:
        x = vt.read(BITE, SR, 2)[:, int(20.4 * SR):int(37.0 * SR)]
        x = x.copy()
        x[:, :int(0.3 * SR)] *= np.linspace(0, 1, int(0.3 * SR))
        x[:, -int(1.5 * SR):] *= np.linspace(1, 0, int(1.5 * SR)) ** 1.5
    else:
        x = trim_tail(vt.read(path, SR, 2))
        f = int(min(1.8, x.shape[1] / SR * 0.08) * SR)
        x[:, -f:] *= np.linspace(1, 0, f) ** 1.5
    x = x * 10 ** ((-10.5 - lufs(x)) / 20)
    marks.append((title, t))
    parts += [x, np.zeros((2, int(0.7 * SR)))]
    t += x.shape[1] / SR + 0.7
mix = np.concatenate(parts[:-1], axis=1)
gb.write(A + '_reel_pre.wav', mix)
# true-peak-safe limiter: run it at 4x the sample rate so peaks between samples are caught too
subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', A + '_reel_pre.wav', '-af',
                'aresample=176400:resampler=soxr,alimiter=limit=0.84:attack=2:release=60:level=disabled,'
                'aresample=44100:resampler=soxr',
                '-c:a', 'libmp3lame', '-b:a', '256k',
                '-metadata', 'title=Never Looked Better - hook reel (demos)', '-metadata', 'artist=rkliveblog',
                '-metadata', 'album=Never Looked Better',
                '-metadata', 'comment=Original beats and arrangements. Vocals generated with ElevenLabs (free plan, non-commercial use).',
                A + 'never-looked-better-hook-reel.mp3'], check=True)
for title, t0 in marks:
    print(f'{int(t0 // 60)}:{int(t0 % 60):02d}  {title}')
print(f'total {mix.shape[1] / SR / 60:.2f} min')

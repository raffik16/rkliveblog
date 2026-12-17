"""Level of every section of a rendered song, and any clicks, from the cues file songs.py writes beside it.

usage: python3 -I sections.py "<render dir>/04 Burrata (Pull Me Apart).wav" [more.wav ...]

Prints each section's RMS (dB) and peak, so a build that doesn't rise, a drop that doesn't hit or a section
that went quiet by accident shows up, then the click candidates: samples whose second difference stands far
out from the level around them (a cut with no fade, a sound that starts off zero). A clean mix prints 0.
Needs numpy and ffmpeg.
"""
import json
import subprocess
import sys

import numpy as np

SR = 44100


def read(path):
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32).reshape(-1, 2).T.astype(float)


def clicks(x, ratio=16.0, floor=0.02):
    m = x.mean(0)
    d = np.abs(np.diff(m, 2))
    w = int(0.01 * SR)
    env = np.sqrt(np.convolve(d ** 2, np.ones(w) / w, 'same')) + 1e-9
    hits = np.where((d / env > ratio) & (d > floor))[0]
    out, last = [], -SR
    for i in hits:                                   # one report per click, not one per sample of it
        if i - last > 0.05 * SR:
            out.append(i / SR)
        last = i
    return out


def report(path):
    x = read(path)
    end = x.shape[1] / SR
    cues = json.load(open(path[:-4] + '.cues.json'))['cues']
    secs = [c for c in cues if c['kind'] == 'section']
    print(f'{path.split("/")[-1]}: {end:.1f} s')
    for a, b in zip(secs, secs[1:] + [dict(t=end, name='end')]):
        seg = x[:, int(a['t'] * SR):int(b['t'] * SR)].mean(0)
        if not len(seg):
            continue
        rms = 10 * np.log10(np.mean(seg ** 2) + 1e-12)
        print(f'   {a["name"]:24} {a["t"]:6.1f} to {b["t"]:6.1f} s   rms {rms:6.1f} dB   peak {np.abs(seg).max():.2f}')
    c = clicks(x)
    print(f'   clicks: {len(c)}' + (' at ' + ', '.join(f'{t:.2f}' for t in c[:12]) + ' s' if c else ''))


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for p in sys.argv[1:]:
        report(p)

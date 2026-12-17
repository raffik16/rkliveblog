"""Measure a mix or a master against studio targets.

usage: python3 -I mixreport.py file.wav|mp3 [more files]  (optional json sections file next to it)

Reports, for the whole file and its loudest 8-bar stretch:
  - integrated loudness, true peak, loudness range, PLR (true peak minus integrated), crest factor
  - band energy per octave-ish band relative to the 0.5-2 kHz mid band, and the long-term spectral slope
  - stereo: correlation and side/mid ratio per band (low end should be mono)
  - low-end share: sub (20-60) vs bass (60-250)
"""
import json
import os
import re
import subprocess
import sys

import numpy as np

SR = 44100
BANDS = [('sub', 20, 60), ('bass', 60, 250), ('lowmid', 250, 500), ('mid', 500, 2000),
         ('upmid', 2000, 6000), ('air', 6000, 16000)]


def read(path):
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32).reshape(-1, 2).T.astype(np.float64)


def ebu(path):
    e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true:framelog=quiet',
                        '-f', 'null', '-'], capture_output=True, text=True).stderr.split('Summary')[1]
    f = lambda k: float(re.search(k + r':\s+(-?[\d.]+|-inf)', e).group(1))
    return dict(I=f('I'), LRA=f('LRA'), TP=f('Peak'))


def short_term(x, win=3.0, hop=1.0):
    """Plain RMS of the mid channel in dB, windowed"""
    m = x.mean(0)
    n, h = int(win * SR), int(hop * SR)
    vals = [10 * np.log10(np.mean(m[i:i + n] ** 2) + 1e-12) for i in range(0, max(1, len(m) - n), h)]
    return np.array(vals)


def spectrum(x):
    """Welch average power spectrum of mid and side, 8192-point"""
    N = 8192
    w = np.hanning(N)
    mid, side = (x[0] + x[1]) / 2, (x[0] - x[1]) / 2
    P = np.zeros(N // 2 + 1)
    S = np.zeros(N // 2 + 1)
    L = np.zeros(N // 2 + 1)
    R = np.zeros(N // 2 + 1)
    C = np.zeros(N // 2 + 1)
    k = 0
    for i in range(0, mid.size - N, N // 2):
        fm = np.fft.rfft(mid[i:i + N] * w)
        fs = np.fft.rfft(side[i:i + N] * w)
        fl = np.fft.rfft(x[0, i:i + N] * w)
        fr = np.fft.rfft(x[1, i:i + N] * w)
        P += np.abs(fm) ** 2
        S += np.abs(fs) ** 2
        L += np.abs(fl) ** 2
        R += np.abs(fr) ** 2
        C += (fl * np.conj(fr)).real
        k += 1
    f = np.fft.rfftfreq(N, 1 / SR)
    return f, P / k, S / k, L / k, R / k, C / k


def report(x, label):
    f, P, S, L, R, C = spectrum(x)
    tot = {}
    for name, a, b in BANDS:
        sel = (f >= a) & (f < b)
        tot[name] = (P[sel].sum(), S[sel].sum(), L[sel].sum(), R[sel].sum(), C[sel].sum())
    ref = tot['mid'][0]
    bands = '  '.join(f'{n} {10 * np.log10(tot[n][0] / ref):+5.1f}' for n, _, _ in BANDS)
    width = '  '.join(f'{n} {10 * np.log10(tot[n][1] / (tot[n][0] + 1e-20) + 1e-12):+5.0f}' for n, _, _ in BANDS)
    corr = '  '.join(f'{n} {tot[n][4] / np.sqrt(tot[n][2] * tot[n][3] + 1e-30):+.2f}' for n, _, _ in BANDS)
    # spectral slope: fit dB of 1/3-octave band power density vs log2 f from 60 Hz to 12 kHz
    centres = 60 * 2 ** (np.arange(0, 7.65, 1 / 3))
    pts = []
    for c in centres:
        sel = (f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))
        pts.append(10 * np.log10(P[sel].sum() + 1e-20))
    slope = np.polyfit(np.log2(centres), pts, 1)[0]
    pk = np.abs(x).max()
    rms = np.sqrt(np.mean(x ** 2))
    print(f'  [{label}] bands vs mid (dB): {bands}')
    print(f'  [{label}] side/mid (dB):      {width}')
    print(f'  [{label}] L/R correlation:    {corr}')
    print(f'  [{label}] slope {slope:+.2f} dB/oct (1/3-oct power, 60 Hz-12 kHz), crest {20 * np.log10(pk / rms):.1f} dB')
    return dict(slope=slope, bands={n: 10 * np.log10(tot[n][0] / ref) for n, _, _ in BANDS})


def main(paths):
    for p in paths:
        x = read(p)
        e = ebu(p)
        print(f'{os.path.basename(p)}: {x.shape[1] / SR:.1f} s  I {e["I"]:.1f} LUFS  TP {e["TP"]:+.1f} dBTP  '
              f'LRA {e["LRA"]:.1f} LU  PLR {e["TP"] - e["I"]:.1f} dB')
        report(x, 'whole')
        st = short_term(x, 15.0, 1.0)
        i = int(np.argmax(st))
        seg = x[:, i * SR:i * SR + 15 * SR]
        report(seg, f'loudest 15 s @ {i // 60}:{i % 60:02d}')


if __name__ == '__main__':
    main(sys.argv[1:])

"""Lead vocal level against everything else, in loudness (LUFS) over the stretches where she sings.
python3 -I tools/voxratio.py STEMS_DIR/SONG"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import numpy as np  # noqa: E402
import mixreport as mr  # noqa: E402
import studio  # noqa: E402

SR = mr.SR
d = sys.argv[1]
B = {f[:-4]: mr.read(os.path.join(d, f)) for f in os.listdir(d) if f.endswith('.wav')}
n = max(v.shape[1] for v in B.values())
B = {k: np.pad(v, ((0, 0), (0, n - v.shape[1]))) for k, v in B.items()}
v = B['vox']
rest = sum(x for k, x in B.items() if k not in ('vox', 'vverb', 'vdelay'))
w = int(0.4 * SR)
k = n // w
e = np.sqrt(np.mean(v.mean(0)[:k * w].reshape(k, w) ** 2, 1))
on = np.repeat(e > e.max() * 10 ** (-20 / 20), w)
on = np.pad(on, (0, n - len(on)))
Iv, _ = studio.loudness(v[:, on])
Ir, _ = studio.loudness(rest[:, on])
print(f'  {os.path.basename(d):20s} vocal {Iv:.1f} LUFS  rest {Ir:.1f} LUFS  vocal over rest {Iv - Ir:+.1f} dB  ({on.mean() * 100:.0f}% of the song)')

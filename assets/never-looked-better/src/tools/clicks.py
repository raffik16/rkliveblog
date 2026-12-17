"""Find clicks: sample jumps that stand far out from their surroundings, in the tonal stems (not the drums, whose
transients are meant to be sharp). python3 -I tools/clicks.py STEMS_DIR/SONG [ratio]"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import mixreport as mr  # noqa: E402

SR = mr.SR
SKIP = {'kick', 'drums', 'tops', 'fx'}


def clicks(x, ratio=14.0, floor=0.01):
    m = x.mean(0)
    d = np.abs(np.diff(m, 2))
    w = int(0.01 * SR)
    env = np.sqrt(np.convolve(d ** 2, np.ones(w) / w, 'same')) + 1e-9
    hits = np.where((d / env > ratio) & (d > floor))[0]
    out, last = [], -SR
    for i in hits:
        if i - last > 0.05 * SR:
            out.append((i / SR, float(d[i] / env[i]), float(d[i])))
        last = i
    return out


if __name__ == '__main__':
    d = sys.argv[1]
    ratio = float(sys.argv[2]) if len(sys.argv) > 2 else 14.0
    for f in sorted(os.listdir(d)):
        if not f.endswith('.wav') or f[:-4] in SKIP:
            continue
        c = clicks(mr.read(os.path.join(d, f)), ratio)
        print(f'  {f[:-4]:7s} {len(c):3d}  ' + '  '.join(f'{t // 60:.0f}:{t % 60:05.2f} (x{r:.0f})' for t, r, a in c[:8]))

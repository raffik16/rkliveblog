"""Remix a song from its processed stems, fast: per-bus gain and EQ, then the master chain, then the numbers.

python3 -I tools/remix.py STEMS_DIR SONG_NAME '{"gain": {"tops": -2}, "eq": {"drums": [["lp", 9000]]}, "master": {"lufs": -8}}'
Stems are the post-fader buses songs.py writes with NLB_STEMS; the arrangement does not re-render.
Prints which bus owns each band, the mix balance and slope, and the master's loudness. Add "write": path to save it.
"""
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import numpy as np  # noqa: E402
import gb  # noqa: E402
import studio  # noqa: E402
import mixreport as mr  # noqa: E402

SR = gb.SR


def welch(x):
    m = x.mean(0)
    N = 8192
    w = np.hanning(N)
    P = np.zeros(N // 2 + 1)
    k = 0
    for i in range(0, len(m) - N, N):
        P += np.abs(np.fft.rfft(m[i:i + N] * w)) ** 2
        k += 1
    return P / max(k, 1)


def main(stems, song, opts, master_cfg):
    d = os.path.join(stems, song)
    B = {f[:-4]: mr.read(os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.endswith('.wav')}
    n = max(v.shape[1] for v in B.values())
    for k in B:
        B[k] = np.pad(B[k], ((0, 0), (0, n - B[k].shape[1])))
        if k in opts.get('eq', {}):            # the mixer levels a bus after its EQ: do the same
            a0 = studio.active_db(B[k])
            B[k] = studio.eq(B[k], *[tuple(b) for b in opts['eq'][k]])
            B[k] = B[k] * studio.lin(a0 - studio.active_db(B[k]))
        B[k] = B[k] * studio.lin(opts.get('gain', {}).get(k, 0.0))
    mix = sum(B.values())
    f = np.fft.rfftfreq(8192, 1 / SR)
    sel = {name: (f >= a) & (f < b) for name, a, b in mr.BANDS}
    Pm = welch(mix)
    ref = Pm[sel['mid']].sum()
    print(f'{song}: who owns each band (share of the band, %), and the bus level in that band vs the mix mid band (dB)')
    print('  ' + ' ' * 7 + ''.join(f'{nm:>13s}' for nm, _, _ in mr.BANDS))
    for k, v in B.items():
        P = welch(v)
        row = ''.join(f'{100 * P[sel[nm]].sum() / (Pm[sel[nm]].sum() + 1e-20):6.0f}%{10 * np.log10(P[sel[nm]].sum() / ref + 1e-20):+6.1f}'
                      for nm, _, _ in mr.BANDS)
        print(f'  {k:7s}{row}  active {studio.active_db(v):.1f}')
    mr.report(mix, 'premix')
    cfg = dict(master_cfg, **opts.get('master', {}))
    info = {}
    y = studio.master_chain(mix, report=info, **cfg)
    I, TP = studio.loudness(y)
    m = mr.short_term(y)
    print(f'  master: I {I:.1f} LUFS  TP {TP:.1f}  PLR {20 * np.log10(np.abs(y).max()) - I:.1f}  '
          f'tone [{info["tone"]}]  limiter push {info["lim_gain"]:+.1f} dB')
    r = mr.report(y, 'master')
    if opts.get('write'):
        gb.write(opts['write'], y)
    return r


if __name__ == '__main__':
    sys.path.insert(0, os.path.join(HERE, '..'))
    import songs  # noqa: E402
    stems, song = sys.argv[1], sys.argv[2]
    opts = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
    cfg = next(c for nm, fn, c in songs.TRACKS.values() if nm == song)
    main(stems, song, opts, studio.merge(studio.DEFAULT, cfg)['master'])

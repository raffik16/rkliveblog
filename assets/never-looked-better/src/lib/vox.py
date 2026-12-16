"""Vocal production: chain, tuning (PSOLA), shifting, doubles, chops."""
import numpy as np
import gb
import vt

SR = gb.SR

SCALES = {'minor': [0, 2, 3, 5, 7, 8, 10], 'major': [0, 2, 4, 5, 7, 9, 11]}


def chain(x, air=3.0, presence=2.5, comp=4, drive=1.4, hp=110):
    """The lead vocal chain: low cut, mud out, presence and air up, levelled, a little drive"""
    y = gb.ff(x, f'highpass=f={hp},equalizer=f=250:t=q:w=1:g=-2.5,equalizer=f=3500:t=q:w=1.2:g={presence},'
                 f'equalizer=f=11000:t=q:w=0.8:g={air},'
                 f'acompressor=threshold=0.08:ratio={comp}:attack=2:release=80:makeup=2.5')
    return gb.sat(y, drive)


def phone(x):
    """A phone voice note: narrow band, heavily squashed, a little grit"""
    y = gb.ff(x, 'highpass=f=280,lowpass=f=5200,equalizer=f=1800:t=q:w=1:g=4,'
                 'acompressor=threshold=0.03:ratio=10:attack=1:release=60:makeup=4')
    return gb.sat(y, 2.0)


def shift(x, semis, formant='preserved'):
    if abs(semis) < 1e-3:
        return x.copy()
    y = gb.ff(x, 'rubberband=pitch=%.6f:formant=%s:pitchq=quality' % (2 ** (semis / 12), formant))
    return y[:len(x)] if len(y) >= len(x) else np.pad(y, (0, len(x) - len(y)))


def stretch(x, ratio):
    """Time-stretch by ratio (>1 longer), pitch kept"""
    return gb.ff(x, 'rubberband=tempo=%.6f:pitchq=quality' % (1 / ratio))


def cut(x, a, b, fi=0.005, fo=0.03):
    y = x[int(a * SR):int(b * SR)].copy()
    i, o = min(int(fi * SR), len(y) // 4), min(int(fo * SR), len(y) // 3)
    if i:
        y[:i] *= np.linspace(0, 1, i)
    if o:
        y[-o:] *= np.linspace(1, 0, o)
    return y


def snap(m, key, scale='minor'):
    """Nearest scale note to MIDI m in the given key (key as pitch class 0..11)"""
    pcs = [(key + s) % 12 for s in SCALES[scale]]
    base = np.floor(m)
    best, bd = None, 99
    for c in range(int(base) - 2, int(base) + 3):
        if c % 12 in pcs and abs(c - m) < bd:
            best, bd = c, abs(c - m)
    return best


def f0_track(x, hop=0.005):
    f = vt.yin(x[::2], 22050, hop=hop, lo=80, hi=900)
    return f, hop


def psola(x, target, hop=0.005, f0=None):
    """Retune x so its pitch follows target(t, f0_hz) -> target Hz (or None to leave as is).

    Time-domain PSOLA: grains two periods long, cut at the input's pitch marks and laid at the
    target's spacing. Formants stay where they are, so the voice keeps its character.
    """
    if f0 is None:
        f0, hop = f0_track(x, hop)
    n = len(x)
    tf = np.arange(len(f0)) * hop + 1024 / 22050  # frame centres (YIN frame is 2048 at 22.05k)
    voiced = ~np.isnan(f0)
    # clean tiny gaps
    fz = f0.copy()
    for i in range(1, len(fz) - 1):
        if np.isnan(fz[i]) and not np.isnan(fz[i - 1]) and not np.isnan(fz[i + 1]):
            fz[i] = 0.5 * (fz[i - 1] + fz[i + 1])
    voiced = ~np.isnan(fz)
    out = np.zeros(n + SR)
    wsum = np.zeros(n + SR)
    # regions of voicing
    regions, start = [], None
    for i, v in enumerate(voiced):
        if v and start is None:
            start = i
        if (not v or i == len(voiced) - 1) and start is not None:
            end = i if not v else i + 1
            if end - start >= 4:
                regions.append((start, end))
            start = None
    lp = gb.ff(x, 'lowpass=f=900')
    covered = np.zeros(n, bool)
    for a, b in regions:
        t0, t1 = tf[a], tf[b - 1] + hop
        i0, i1 = int(t0 * SR), min(int(t1 * SR), n - 1)
        f_at = lambda s: np.interp(s / SR, tf[a:b], fz[a:b])
        # analysis marks, snapped to waveform peaks
        marks, s = [], i0
        while s < i1:
            T = SR / f_at(s)
            w0, w1 = int(max(i0, s - T * 0.3)), int(min(i1, s + T * 0.3)) + 1
            if w1 > w0:
                s = w0 + int(np.argmax(lp[w0:w1]))
            if marks and s <= marks[-1] + T * 0.5:
                s = int(marks[-1] + T)
            marks.append(s)
            s = int(s + SR / f_at(s))
        marks = np.array(marks)
        if len(marks) < 3:
            continue
        # synthesis marks at the target spacing
        s = float(marks[0])
        while s < marks[-1]:
            fa = f_at(s)
            ft = target(s / SR, fa) or fa
            k = int(np.argmin(np.abs(marks - s)))
            T = int(SR / fa)
            c = marks[k]
            g0, g1 = c - T, c + T
            if g0 < 0 or g1 >= n:
                s += SR / ft
                continue
            w = np.hanning(2 * T + 1)[:2 * T]
            p = int(s)
            out[p - T:p + T] += x[g0:g1] * w
            wsum[p - T:p + T] += w
            s += SR / ft
        covered[i0:i1] = True
    y = np.where(wsum[:n] > 0.05, out[:n] / np.maximum(wsum[:n], 0.5), 0)
    # unvoiced parts come straight from the input, crossfaded in
    m = gb.onepole_lp(covered.astype(float), 200)
    return y * m + x * (1 - m)


def tune_to_notes(x, notes, glide=0.03, keep_vibrato=0.25):
    """notes: list of (start_s, end_s, midi). Inside a note the pitch is pulled to it (keeping a little of
    the natural movement); outside the notes the voice is left alone."""
    f0, hop = f0_track(x)

    def target(t, fa):
        for a, b, m in notes:
            if a <= t < b:
                ma = vt.midi(fa)
                return gb.hz(m + keep_vibrato * (ma - np.round(ma)) * 0)
        return None
    return psola(x, target, hop, f0)


def autotune(x, key, scale='minor', amount=1.0, offset=0.0):
    """Snap every moment of pitch to the nearest scale note: amount 1 is the hard, robotic setting"""
    f0, hop = f0_track(x)
    held = {'n': None}

    def target(t, fa):
        m = vt.midi(fa) + offset
        n = snap(m, key, scale)
        if held['n'] is not None and abs(m - held['n']) < 0.7:  # hysteresis: stay on a note
            n = held['n']
        held['n'] = n
        return gb.hz((n - offset) * amount + (m - offset) * (1 - amount) + offset)
    return psola(x, target, hop, f0)


def double(x, cents=9, ms=(14, 21), gain=0.55):
    """Two thin copies, slightly detuned and late, hard left and right"""
    a = shift(x, cents / 100)
    b = shift(x, -cents / 100)
    da, db = int(ms[0] / 1000 * SR), int(ms[1] / 1000 * SR)
    a = np.concatenate([np.zeros(da), a])[:len(x)]
    b = np.concatenate([np.zeros(db), b])[:len(x)]
    return np.stack([a, b]) * gain


def chop(x, a, b, semis=0.0, formant='preserved', fo=0.012):
    y = cut(x, a, b, 0.003, fo)
    return shift(y, semis, formant) if semis else y


def median_midi(x):
    f, _ = f0_track(x)
    f = f[~np.isnan(f)]
    return float(np.median(vt.midi(f))) if len(f) else float('nan')

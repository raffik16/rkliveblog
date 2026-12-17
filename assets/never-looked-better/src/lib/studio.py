"""Studio pass: layered drums tuned to the key, genre basses, bus processing and a mastering chain.

Everything is numpy plus ffmpeg filters, at 44.1 kHz. Sounds are mono numpy arrays unless they say stereo.
"""
import re
import subprocess

import numpy as np

import gb

SR = gb.SR


# ------------------------------------------------------------------ helpers
def db(x):
    return 20 * np.log10(np.maximum(np.abs(x), 1e-12))


def lin(d):
    return 10 ** (d / 20)


def t_(n):
    return np.arange(n) / SR


def edge(y, a=0.0015, r=0.004):
    """Short fade in and out so no sound starts or stops with a click"""
    y = np.array(y, float)
    na, nr = min(int(a * SR), len(y) // 4), min(int(r * SR), len(y) // 4)
    if na:
        y[:na] *= np.linspace(0, 1, na)
    if nr:
        y[-nr:] *= np.linspace(1, 0, nr)
    return y


def noise(n):
    return gb.RNG.standard_normal(n)


def sine_glide(f, n):
    """Sine with a per-sample frequency array (or scalar), phase continuous"""
    f = np.broadcast_to(np.asarray(f, float), (n,))
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def hp(x, f, poles=2):
    return gb.ff(x, ','.join([f'highpass=f={f}'] * (poles // 2)))


def lp(x, f, poles=2):
    return gb.ff(x, ','.join([f'lowpass=f={f}'] * (poles // 2)))


def bp(x, f, q=1.0):
    return gb.ff(x, f'bandpass=f={f}:t=q:w={q}')


def env_hold(n, hold, tau, curve=1.0):
    t = t_(n)
    return np.where(t < hold, 1.0, np.exp(-(t - hold) / tau)) ** curve


def follower(x, attack, release):
    """Peak envelope with separate attack/release (ms), worked out in blocks of 32 samples"""
    a = np.abs(x) if np.ndim(x) == 1 else np.abs(x).max(0)
    B = 32
    n = len(a)
    blk = np.concatenate([a, np.zeros((-n) % B)]).reshape(-1, B).max(1)
    ga, gr = np.exp(-B / (attack / 1000 * SR)), np.exp(-B / (release / 1000 * SR))
    e = np.empty(len(blk))
    s = 0.0
    for i, v in enumerate(blk):
        s = ga * s + (1 - ga) * v if v > s else gr * s + (1 - gr) * v
        e[i] = s
    return np.interp(np.arange(n), np.arange(len(blk)) * B + B / 2, e)


# ------------------------------------------------------------------ drums
def kick(f0, f_hi=None, pitch_tau=0.03, decay=0.28, hold=0.03, length=None, click=0.35, knock=0.4, drive=1.6,
         knock_f=None, click_hp=3000, curve=1.0):
    """Layered kick: a sub sine that falls from f_hi to f0 (the note of the song), a short 'knock' an octave or so up
    for punch on small speakers, and a filtered-noise beater click. f0 in Hz."""
    f_hi = f_hi or f0 * 4
    length = length or hold + decay * 4.5
    n = int(length * SR)
    t = t_(n)
    f = f0 + (f_hi - f0) * np.exp(-t / pitch_tau)
    body = sine_glide(f, n) * env_hold(n, hold, decay, curve)
    kf = knock_f or f0 * 2.6
    kn = sine_glide(kf * (1 + 0.6 * np.exp(-t / 0.006)), n) * np.exp(-t / 0.018)
    nc = int(0.012 * SR)
    cl = np.zeros(n)
    c = hp(noise(nc), click_hp, 4) * np.exp(-t_(nc) / 0.0018)
    cl[:nc] = c / (np.abs(c).max() + 1e-9)
    y = body + knock * kn + click * cl
    y = np.tanh(drive * y) / np.tanh(drive)
    return edge(gb.norm(y, 0.97), 0.0005, 0.01)


def clap(bursts=4, gap=0.0085, tail=0.16, f=1150, q=0.75, body=0.0, body_f=200, hp_f=500):
    """Several quick noise bursts (several hands) and a longer diffuse tail, band-passed around f"""
    n = int((bursts * gap + tail * 5) * SR)
    t = t_(n)
    e = np.zeros(n)
    for k in range(bursts):
        tt = t - k * gap * (1 + 0.15 * (k % 2))
        last = k == bursts - 1
        e += np.where(tt >= 0, np.exp(-np.maximum(tt, 0) / (tail if last else 0.0045)) * (1 if last else 0.8), 0)
    y = gb.ff(noise(n) * e, f'bandpass=f={f}:t=q:w={q},highpass=f={hp_f},equalizer=f=2600:t=q:w=1:g=3')
    y /= np.abs(y).max() + 1e-9
    if body:
        y += body * sine_glide(body_f * (1 + 0.4 * np.exp(-t / 0.008)), n) * np.exp(-t / 0.04)
    return edge(gb.norm(np.tanh(1.3 * y), 0.9), 0.0003, 0.02)


def snare(body_f=200, body_tau=0.06, noise_tau=0.14, noise_hp=1200, noise_lp=11000, crack=0.5, mix=0.6, drive=1.5,
          length=0.45):
    """Snare: a tuned shell (two modes), noise wires, and a bright crack transient"""
    n = int(length * SR)
    t = t_(n)
    shell = (sine_glide(body_f * (1 + 0.35 * np.exp(-t / 0.01)), n) + 0.5 * sine_glide(body_f * 1.62, n) * np.exp(-t / 0.03))
    shell *= np.exp(-t / body_tau)
    wires = gb.ff(noise(n), f'highpass=f={noise_hp},lowpass=f={noise_lp},equalizer=f=5000:t=q:w=1:g=3') * np.exp(-t / noise_tau)
    wires /= np.abs(wires).max() + 1e-9
    cr = hp(noise(n), 2500, 4) * np.exp(-t / 0.004)
    cr /= np.abs(cr).max() + 1e-9
    y = (1 - mix) * shell + mix * wires + crack * cr
    return edge(gb.norm(np.tanh(drive * y), 0.92), 0.0003, 0.02)


_METAL = np.array([205.3, 304.4, 369.6, 522.7, 540.0, 800.0])


def hat(decay=0.045, open_=False, tone=0.55, f_bp=9500, f_hp=6500, length=None):
    """Hat from six detuned square oscillators (the metallic part) plus noise, band-passed high"""
    length = length or (decay * 6 if open_ else decay * 5)
    n = int(length * SR)
    t = t_(n)
    n4 = n * 4
    t4 = np.arange(n4) / (SR * 4)
    metal = sum(np.sign(np.sin(2 * np.pi * f * 1.73 * t4)) for f in _METAL) / 6
    metal = gb.down4(metal)[:n]
    y = tone * metal + (1 - tone) * noise(n)
    y = gb.ff(y, f'highpass=f={f_hp},highpass=f={f_hp},bandpass=f={f_bp}:t=q:w=0.6')
    e = np.exp(-t / decay) * np.minimum(t / 0.0007, 1)
    if open_:
        e = np.exp(-t / decay) ** 0.8 * np.minimum(t / 0.001, 1)
    return edge(gb.norm(y * e, 0.8), 0.0003, 0.008)


def ride(decay=0.35, f=5200):
    n = int(decay * 5 * SR)
    t = t_(n)
    n4 = n * 4
    t4 = np.arange(n4) / (SR * 4)
    metal = gb.down4(sum(np.sign(np.sin(2 * np.pi * f_ * 2.97 * t4)) for f_ in _METAL) / 6)[:n]
    bell = sine_glide(f * 0.62, n) * np.exp(-t / 0.08) * 0.3
    y = gb.ff(metal * 0.7 + 0.3 * noise(n), f'highpass=f=3500,bandpass=f={f}:t=q:w=0.9') + bell
    return edge(gb.norm(y * np.exp(-t / decay) * np.minimum(t / 0.0008, 1), 0.7), 0.0003, 0.02)


def shaker(decay=0.04, swell=0.012, f=7000):
    n = int((swell + decay * 5) * SR)
    t = t_(n)
    e = np.where(t < swell, (t / swell) ** 2, np.exp(-(t - swell) / decay))
    y = gb.ff(noise(n), f'highpass=f=4000,bandpass=f={f}:t=q:w=0.9') * e
    return edge(gb.norm(y, 0.6), 0.0005, 0.005)


def conga(f=320, decay=0.12, slap=0.25):
    n = int(decay * 5 * SR)
    t = t_(n)
    y = sine_glide(f * (1 + 0.18 * np.exp(-t / 0.01)), n) * np.exp(-t / decay)
    y += 0.25 * sine_glide(f * 1.5, n) * np.exp(-t / (decay * 0.5))
    y += slap * bp(noise(n), 2500, 1.2) * np.exp(-t / 0.006)
    return edge(gb.norm(np.tanh(1.4 * y), 0.8), 0.0003, 0.01)


def rim(f=1700, decay=0.012):
    n = int(0.09 * SR)
    t = t_(n)
    y = (0.6 * np.sin(2 * np.pi * f * t) + np.sin(2 * np.pi * f * 0.31 * t)) * np.exp(-t / decay)
    y += 0.3 * hp(noise(n), 3000) * np.exp(-t / 0.002)
    return edge(gb.norm(np.tanh(2 * y), 0.7), 0.0002, 0.005)


def tom(f=160, decay=0.18):
    n = int(decay * 5 * SR)
    t = t_(n)
    y = sine_glide(f * (1 + 0.3 * np.exp(-t / 0.02)), n) * np.exp(-t / decay)
    y += 0.15 * bp(noise(n), f * 4, 1) * np.exp(-t / 0.02)
    return edge(gb.norm(y, 0.85), 0.0003, 0.01)


def crash(decay=1.6, f_hp=3000):
    n = int(decay * 3 * SR)
    t = t_(n)
    n4 = n * 4
    t4 = np.arange(n4) / (SR * 4)
    metal = gb.down4(sum(np.sign(np.sin(2 * np.pi * f_ * 4.1 * t4 + i)) for i, f_ in enumerate(_METAL)) / 6)[:n]
    y = gb.ff(0.45 * metal + 0.55 * noise(n), f'highpass=f={f_hp},lowpass=f=15000')
    e = np.exp(-t / (decay * 0.45)) * np.minimum(t / 0.001, 1)
    return edge(gb.norm(y * e, 0.6), 0.0003, 0.2)


def impact(f0=45, decay=0.9):
    """A sub drop plus a noise boom for the first downbeat of a drop"""
    n = int(decay * 4 * SR)
    t = t_(n)
    y = sine_glide(f0 + 70 * np.exp(-t / 0.08), n) * np.exp(-t / decay)
    y += 0.4 * lp(noise(n), 400) * np.exp(-t / 0.25)
    return edge(gb.norm(y, 0.9), 0.001, 0.3)


def white_riser(dur, f_lo=400, f_hi=12000, curve=2.0):
    """Noise sweep: band-pass rising on an exponential curve, swelling louder"""
    n = int(dur * SR)
    t = t_(n)
    cut = f_lo * (f_hi / f_lo) ** ((t / dur) ** 1.2)
    y = gb.svf(noise(n), cut, 0.55, 'bp') * (t / dur) ** curve
    return edge(gb.norm(y, 0.6), 0.05, 0.01)


def reverse_swell(x, dur):
    """A reversed reverb swell of a sound, ending exactly at its start: use with add(..., beat - dur)"""
    w = gb.reverb(x, dur * 1.2, 0.0, 9000).mean(0)
    n = int(dur * SR)
    w = w[:n] if len(w) >= n else np.pad(w, (0, n - len(w)))
    y = w[::-1] * np.linspace(0, 1, n) ** 2
    return edge(gb.norm(y, 0.6), 0.01, 0.003)


# ------------------------------------------------------------------ basses (render at 4x, filter down)
def _ph(f, n4, phase=0.0):
    return (phase + np.cumsum(np.broadcast_to(f, (n4,))) / (SR * 4)) % 1.0


def sub(m, dur, attack=0.004, release=0.025, drive=1.2, glide_from=None, glide=0.04):
    n = int(dur * SR)
    t = t_(n)
    f = np.full(n, gb.hz(m))
    if glide_from is not None:
        f = gb.hz(m) * (gb.hz(glide_from) / gb.hz(m)) ** np.exp(-t / glide)
    y = np.tanh(drive * sine_glide(f, n)) / np.tanh(drive)
    e = np.minimum(t / attack, 1)
    r = min(int(release * SR), n // 2)
    e[-r:] *= np.linspace(1, 0, r) ** 1.5
    return y * e


def reese(m, dur, voices=4, cents=18, cutoff=900, res=0.25, drive=2.2, move_hz=0.5, phase_depth=0.6, seed=0):
    """Detuned saw stack, slow comb/phaser movement, filtered and driven. Mid-range only: add the sub separately."""
    n = int(dur * SR)
    n4 = n * 4
    rng = np.random.default_rng(seed + m)
    y = np.zeros(n4)
    for v in range(voices):
        d = cents * (2 * v / (voices - 1) - 1) if voices > 1 else 0
        ph = _ph(gb.hz(m) * 2 ** (d / 1200), n4, rng.random())
        y += 2 * ph - 1
    y = gb.down4(y / voices ** 0.7)[:n]
    t = t_(n)
    # moving comb (a phaser-like sweep): add a copy delayed by 0.6-3 ms, delay swept by a slow LFO
    dl = (0.0016 + 0.0012 * np.sin(2 * np.pi * move_hz * t)) * SR
    idx = np.clip(np.arange(n) - dl, 0, n - 1)
    i0 = idx.astype(int)
    fr = idx - i0
    i1 = np.minimum(i0 + 1, n - 1)
    y = y + phase_depth * (y[i0] * (1 - fr) + y[i1] * fr)
    y = gb.svf(y, cutoff, res)
    y = np.tanh(drive * y / (np.abs(y).max() + 1e-9)) / np.tanh(drive)
    y = hp(y, 90, 4)
    return edge(y, 0.003, 0.02)


def organ_bass(m, dur, cutoff=1400, drive=2.0, wobble=0.0, wob_hz=4.0, glide_from=None):
    """Bassline 'organ'/warp bass: square + octave square + sub, with optional pitch-warp wobble"""
    n = int(dur * SR)
    n4 = n * 4
    t4 = np.arange(n4) / (SR * 4)
    f = np.full(n4, gb.hz(m))
    if glide_from is not None:
        f = gb.hz(m) * (gb.hz(glide_from) / gb.hz(m)) ** np.exp(-t4 / 0.035)
    if wobble:
        f = f * 2 ** (wobble / 12 * np.sin(2 * np.pi * wob_hz * t4) * np.minimum(t4 / 0.06, 1))
    a = np.where(_ph(f, n4) < 0.5, 1.0, -1.0)
    b = np.where(_ph(f * 2, n4, 0.25) < 0.42, 1.0, -1.0)
    y = gb.down4(0.7 * a + 0.35 * b)[:n]
    t = t_(n)
    y = gb.svf(y, cutoff * (0.55 + 0.45 * np.exp(-t / 0.12)), 0.3)
    y = np.tanh(drive * y) / np.tanh(drive)
    return edge(y, 0.002, 0.015)


# ------------------------------------------------------------------ processing (mono or stereo arrays)
def _apply(x, filt):
    if np.ndim(x) == 2:
        return gb.ff(x, filt, ch=2)
    return gb.ff(x, filt)


def eq(x, *bands):
    """bands: ('hp', f) ('lp', f) ('peak', f, q, g) ('low', f, g) ('high', f, g)"""
    parts = []
    for b in bands:
        k = b[0]
        if k == 'hp':
            parts.append(f'highpass=f={b[1]}')
        elif k == 'lp':
            parts.append(f'lowpass=f={b[1]}')
        elif k == 'peak':
            parts.append(f'equalizer=f={b[1]}:t=q:w={b[2]}:g={b[3]}')
        elif k == 'low':
            parts.append(f'lowshelf=f={b[1]}:g={b[2]}')
        elif k == 'high':
            parts.append(f'highshelf=f={b[1]}:g={b[2]}')
    return _apply(x, ','.join(parts)) if parts else x


def comp(x, thr_db=-18, ratio=3, attack=10, release=120, makeup_db=0, knee=2.0, mix=1.0, detection='peak'):
    """ffmpeg acompressor; mix < 1 is parallel compression"""
    return _apply(x, f'acompressor=threshold={lin(thr_db):.6f}:ratio={ratio}:attack={attack}:release={release}:'
                     f'makeup={lin(makeup_db):.4f}:knee={knee}:detection={detection}:mix={mix}')


def transient(x, attack_db=3.0, sustain_db=0.0):
    """Transient shaper: compares a fast and a slow envelope; boosts where the fast one leads (the hit)"""
    fast = follower(x, 0.3, 30)
    slow = follower(x, 15, 120)
    d = np.clip((fast - slow) / (fast + 1e-9), 0, 1)
    g = lin(attack_db * d + sustain_db * (1 - d))
    return x * g


def sat(x, drive=1.5, mix=1.0):
    y = np.tanh(drive * x) / np.tanh(drive)
    return mix * y + (1 - mix) * x


def ms(x):
    return (x[0] + x[1]) / 2, (x[0] - x[1]) / 2


def lr(m, s_):
    return np.stack([m + s_, m - s_])


def mono_below(x, f=120):
    """Keep everything under f Hz in the middle (24 dB/octave on the side channel)"""
    m, s_ = ms(x)
    return lr(m, hp(s_, f, 4))


def width(x, amount=1.0, above=300):
    """Scale the side channel above a frequency"""
    m, s_ = ms(x)
    hi = hp(s_, above, 2)
    return lr(m, s_ - hi + hi * amount)


def deess(x, f=6500, thr_db=-30, ratio=4, attack=1, release=40):
    """Split at f; turn the top band down when it gets loud relative to a threshold"""
    hi = _apply(x, f'highpass=f={f},highpass=f={f}')
    lo = x - hi
    e = follower(hi, attack, release)
    over = np.maximum(db(e) - thr_db, 0)
    g = lin(-over * (1 - 1 / ratio))
    return lo + hi * g


def oversampled(x, fn, factor=4):
    """Run a static nonlinearity at factor x the sample rate"""
    st = np.ndim(x) == 2
    ch = 2 if st else 1
    cmd = ['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', str(ch), '-i', '-', '-af',
           f'aresample={SR * factor}:resampler=soxr', '-f', 'f32le', '-ac', str(ch), '-']
    data = (x.T.copy() if st else x).astype(np.float32).tobytes()
    u = np.frombuffer(subprocess.run(cmd, input=data, capture_output=True, check=True).stdout, np.float32).astype(float)
    u = u.reshape(-1, 2).T if st else u
    u = fn(u)
    cmd = ['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR * factor), '-ac', str(ch), '-i', '-', '-af',
           f'aresample={SR}:resampler=soxr', '-f', 'f32le', '-ac', str(ch), '-']
    data = (u.T.copy() if st else u).astype(np.float32).tobytes()
    d = np.frombuffer(subprocess.run(cmd, input=data, capture_output=True, check=True).stdout, np.float32).astype(float)
    d = d.reshape(-1, 2).T.copy() if st else d
    n = x.shape[-1]
    return d[..., :n] if d.shape[-1] >= n else np.pad(d, [(0, 0)] * (d.ndim - 1) + [(0, n - d.shape[-1])])


def softclip(x, ceiling=0.95, knee=0.6):
    """Soft clipper: linear below knee*ceiling, smooth tanh curve above, never past the ceiling (run oversampled)"""
    k = knee * ceiling
    a = np.abs(x)
    over = a > k
    y = x.copy()
    y[over] = np.sign(x[over]) * (k + (ceiling - k) * np.tanh((a[over] - k) / (ceiling - k)))
    return y


def loudness(x):
    st = np.ndim(x) == 2
    data = (x.T.copy() if st else x).astype(np.float32).tobytes()
    r = subprocess.run(['ffmpeg', '-v', 'info', '-f', 'f32le', '-ar', str(SR), '-ac', '2' if st else '1', '-i', '-',
                        '-af', 'ebur128=peak=true:framelog=quiet', '-f', 'null', '-'], input=data, capture_output=True).stderr.decode()
    s = r.split('Summary')[-1]
    I = float(re.search(r'I:\s+(-?[\d.]+)', s).group(1))
    tp = re.search(r'Peak:\s+(-?[\d.]+|-inf)', s).group(1)
    return I, float(tp) if tp != '-inf' else -120.0


def band_levels(x, bands=((20, 60), (60, 250), (250, 500), (500, 2000), (2000, 6000), (6000, 16000))):
    """Power per band in dB relative to the 500-2000 Hz band (Welch, mid channel)"""
    m = x.mean(0) if np.ndim(x) == 2 else x
    N = 8192
    w = np.hanning(N)
    P = np.zeros(N // 2 + 1)
    k = 0
    for i in range(0, len(m) - N, N):
        P += np.abs(np.fft.rfft(m[i:i + N] * w)) ** 2
        k += 1
    f = np.fft.rfftfreq(N, 1 / SR)
    e = [P[(f >= a) & (f < b)].sum() for a, b in bands]
    return [10 * np.log10(v / e[3] + 1e-20) for v in e]


# ------------------------------------------------------------------ the mix
def active_db(x, floor=-45):
    """Loudness of a bus while it is actually playing: RMS over the 50 ms windows above floor"""
    m = x.mean(0) if np.ndim(x) == 2 else x
    w = int(0.05 * SR)
    k = len(m) // w
    if k == 0:
        return -120.0
    r = 10 * np.log10(np.mean(m[:k * w].reshape(k, w) ** 2, 1) + 1e-12)
    top = r.max()
    on = r[r > max(floor, top - 30)]
    return float(10 * np.log10(np.mean(10 ** (on / 10)))) if len(on) else -120.0


def band_duck(x, key, f_lo=900, f_hi=5000, depth_db=4.0, attack=8, release=180):
    """Make room for the voice: turn only the f_lo..f_hi band of x down while the key (the vocal) is sounding"""
    band = _apply(x, f'highpass=f={f_lo},highpass=f={f_lo},lowpass=f={f_hi},lowpass=f={f_hi}')
    rest = x - band
    e = follower(key, attack, release)
    e = np.clip(e / (np.percentile(e[e > 1e-4], 90) + 1e-9) if (e > 1e-4).any() else e, 0, 1)
    return rest + band * lin(-depth_db * e)


def sidechain(n, times, depth_db=8.0, attack=0.002, hold=0.01, release=0.12, curve=2.0):
    """Volume-shaper style ducking curve: dips at each time, recovers along a shaped curve"""
    g = np.zeros(n)
    t_hold = attack + hold
    L = int((t_hold + release * 1.2) * SR)
    tt = t_(L)
    shape = np.where(tt < attack, tt / attack, np.where(tt < t_hold, 1.0, np.clip(1 - (tt - t_hold) / release, 0, 1) ** curve))
    for s in times:
        i = int(s * SR)
        if i >= n:
            continue
        m = min(L, n - i)
        g[i:i + m] = np.maximum(g[i:i + m], shape[:m])
    return lin(-depth_db * g)


# band power relative to 500 Hz-2 kHz for a dance master whose long-term spectrum falls about 4.5-5 dB/octave
# (per Hz) between 100 Hz and 4 kHz, as measured on chart records; above 6 kHz real masters fall faster
TARGET = dict(sub=6.0, bass=4.5, lowmid=-0.5, upmid=-4.0, air=-7.5)


def tone_moves(x, target, limit=2.5, dead=0.75):
    """Broad mastering EQ moves that pull the long-term balance toward the target, each within +-limit dB"""
    got = dict(zip(['sub', 'bass', 'lowmid', 'mid', 'upmid', 'air'], band_levels(x)))
    d = {k: target[k] - got[k] for k in target}
    clip_ = lambda v: float(np.clip(v if abs(v) > dead else 0.0, -limit, limit))
    lowv = clip_((d['sub'] + d['bass']) / 2)
    moves = [('low', 110, lowv), ('peak', 350, 1.0, clip_(d['lowmid'])), ('peak', 3500, 0.8, clip_(d['upmid'])),
             ('high', 9000, clip_(d['air']))]
    moves = [m for m in moves if abs(m[-1]) > 0]
    return moves, got


def master_chain(mix, lufs=-9.0, tp=-1.0, glue=(-14, 2.0, 30, 200), clip_db=2.0, mono_hz=110, tilt=None, target=None,
                 report=None):
    """HP, mono low end, broad tonal moves toward the target balance, glue compression, soft clip, then a
    true-peak-safe limiter to the target loudness. Returns the master; report gets what each stage did."""
    info = {}
    y = mono_below(eq(mix, ('hp', 25), ('hp', 25)), mono_hz)
    if tilt:
        y = eq(y, *tilt)
    moves, got = tone_moves(y, dict(TARGET, **(target or {})))
    if moves:
        y = eq(y, *moves)
    info['tone'] = ' '.join(f'{m[0]}{m[1]}:{m[-1]:+.1f}' for m in moves) or 'none'
    info['balance_in'] = ' '.join(f'{k}{v:+.1f}' for k, v in got.items() if k != 'mid')
    thr, ratio, att, rel = glue
    I0, _ = loudness(y)
    y = y * lin(-14 - I0)                       # glue works at a known level
    y = comp(y, thr, ratio, att, rel, 0, knee=2.5)
    I1, _ = loudness(y)
    # gain up into the soft clipper so the loudest peaks are shaved by about clip_db
    pk = np.percentile(np.abs(y), 99.995)
    y = y * (lin(clip_db) * 0.95 / pk)
    y = oversampled(y, lambda u: softclip(u, 0.95, 0.55))
    I2, _ = loudness(y)
    ceil = lin(tp - 0.3)
    limit = lambda u: gb.ff(u, f'aresample={SR * 4}:resampler=soxr,alimiter=limit={ceil:.4f}:attack=1:release=40:level=disabled:'
                               f'latency=1,aresample={SR}:resampler=soxr', ch=2)[:, :mix.shape[1]]
    gain, prev = lufs - I2, None
    for _ in range(5):                          # the limiter costs some loudness: aim again (secant) until it lands
        out = limit(y * lin(gain))
        I3, TP = loudness(out)
        if abs(lufs - I3) < 0.1:
            break
        slope = 1.0 if prev is None or abs(I3 - prev[1]) < 1e-3 else float(np.clip((I3 - prev[1]) / (gain - prev[0]), 0.3, 1.0))
        prev = (gain, I3)
        gain += (lufs - I3) / slope
    y = out
    info.update(glue_in=I0, glue_out=I1, after_clip=I2, lim_gain=gain - (lufs - I2), final=I3, tp=TP)
    if report is not None:
        report.update(info)
    return y


# ------------------------------------------------------------------ song mixdown
DEFAULT = dict(
    levels=dict(kick=-15.0, drums=-19.0, tops=-25.0, sub=-18.0, bass=-19.0, music=-21.0, vox=-15.0, fx=-25.0, amb=-27.0),
    tops_eq=(('hp', 350),),
    kick_eq=(('hp', 28),),
    drums_eq=(('hp', 110), ('peak', 400, 1.0, -2.0)),
    drums_comp=(-24, 4, 8, 90, 0.35),            # threshold dB, ratio, attack, release, parallel mix
    bass_eq=(('hp', 30),), bass_mono=160, bass_sat=1.4, sub_lp=140,
    music_eq=(('hp', 170), ('peak', 350, 1.0, -2.0)), music_mono=220, music_width=1.15,
    vox_eq=(('hp', 95), ('peak', 300, 1.2, -2.0), ('peak', 3200, 1.0, 1.5), ('high', 10000, 2.0)),
    vox_deess=(6500, -32, 4), vox_comp=(-20, 3, 4, 90),
    fx_eq=(('hp', 150),), amb_eq=(('hp', 120),),
    # sidechain: bus -> amount (x depth), or (amount, 'kick' | 'duck' | 'both', release s)
    sc=dict(depth=6.0, release=0.14, curve=2.0, buses=dict(sub=1.0, bass=1.0, music=0.6, fx=0.4, mverb=0.7, vverb=0.4)),
    duck=dict(depth=3.5, lo=900, hi=5000),
    verb=dict(seconds=2.2, pre=0.05, rel=-12, eq=(('hp', 200), ('lp', 5000))),
    dly=dict(beats=0.75, fb=0.4, rel=-15, eq=(('hp', 400), ('lp', 5000))),
    mverb=dict(seconds=2.0, rel=-13, eq=(('hp', 300), ('lp', 8000))),
    master=dict(lufs=-9.0, tp=-1.0, glue=(-14, 2.0, 30, 200), clip_db=2.0, mono_hz=110, tilt=None, target=None),
)


def merge(a, b):
    out = dict(a)
    for k, v in (b or {}).items():
        out[k] = merge(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
    return out


def mixdown(s, cfg=None, stems_dir=None, report=True):
    """Process each bus, sidechain to the kick, make room for the voice, set levels, add returns, then master.
    s: a song (buses dict of (2, n) arrays, kicks: list of kick times in seconds, beat: seconds per beat)."""
    c = merge(DEFAULT, cfg)
    B = {k: v for k, v in s.buses.items() if np.abs(v).max() > 0}
    n = s.n
    if 'kick' in B:
        B['kick'] = mono_below(eq(B['kick'], *c['kick_eq']), 20000)
    if 'drums' in B:
        d = eq(B['drums'], *c['drums_eq'])
        thr, ratio, att, rel, mix = c['drums_comp']
        B['drums'] = d * (1 - mix) + comp(d, thr, ratio, att, rel, 6, detection='peak') * mix
    if 'sub' in B:
        m_ = eq(B['sub'].mean(0), ('hp', 25), ('lp', c['sub_lp']), ('lp', c['sub_lp']))
        B['sub'] = np.stack([m_, m_])
    if 'bass' in B:
        B['bass'] = mono_below(sat(eq(B['bass'], *c['bass_eq']), c['bass_sat']), c['bass_mono'])
    if 'music' in B:
        B['music'] = width(mono_below(eq(B['music'], *c['music_eq']), c['music_mono']), c['music_width'])
    if 'vox' in B:
        v = eq(B['vox'], *c['vox_eq'])
        f, thr, ratio = c['vox_deess']
        v = deess(v, f, thr, ratio)
        B['vox'] = comp(v, *c['vox_comp'], 3)
    for k in ('fx', 'amb', 'tops'):
        if k in B:
            B[k] = eq(B[k], *c[k + '_eq'])
    # levels: every bus to its target loudness while playing
    lv = c['levels']
    for k, target in lv.items():
        if k in B:
            B[k] = B[k] * lin(target - active_db(B[k]))
    # returns, set relative to their source
    vref = lv['vox']
    if 'vrev' in B:
        w = gb.reverb(B.pop('vrev').mean(0), c['verb']['seconds'], c['verb']['pre'])
        w = eq(w, *c['verb']['eq'])
        B['vverb'] = w * lin(vref + c['verb']['rel'] - active_db(w))
    if 'vdly' in B:
        w = gb.delay(B.pop('vdly').mean(0), s.beat * c['dly']['beats'], c['dly']['fb'], 6)
        w = eq(w, *c['dly']['eq'])
        B['vdelay'] = w * lin(vref + c['dly']['rel'] - active_db(w))
    if 'mrev' in B:
        w = gb.reverb(B.pop('mrev').mean(0), c['mverb']['seconds'], 0.01, seed=5)
        w = eq(w, *c['mverb']['eq'])
        B['mverb'] = w * lin(lv['music'] + c['mverb']['rel'] - active_db(w))
    # the dry voice pushes its own reverb and delay down a little, so the words stay clear and the tails bloom after
    if 'vox' in B:
        key = B['vox'].mean(0)
        e = follower(key, 10, 250)
        e = np.clip(e / (np.percentile(e[e > 1e-4], 90) + 1e-9), 0, 1) if (e > 1e-4).any() else e
        for k in ('vverb', 'vdelay'):
            if k in B:
                B[k] = B[k] * lin(-4.0 * e)
        for k in ('music', 'mverb', 'fx'):
            if k in B and c['duck']['depth']:
                B[k] = band_duck(B[k], key, c['duck']['lo'], c['duck']['hi'], c['duck']['depth'])
    # sidechain to the kick (and any extra duck points)
    src = dict(kick=sorted(set(round(t, 4) for t in s.kicks)), duck=sorted(set(round(t, 4) for t in getattr(s, 'ducks', []))))
    src['both'] = sorted(set(src['kick'] + src['duck']))
    if c['sc']['depth']:
        for k, spec in c['sc']['buses'].items():
            amt, which, rel = spec if isinstance(spec, tuple) else (spec, 'both', c['sc']['release'])
            if k in B and amt and src[which]:
                B[k] = B[k] * sidechain(n, src[which], c['sc']['depth'] * amt, release=rel, curve=c['sc']['curve'])
    if report:
        print('   ' + '  '.join(f'{k} {active_db(v):.1f}' for k, v in B.items()), flush=True)
    if stems_dir:
        import os
        os.makedirs(stems_dir, exist_ok=True)
        for k, v in B.items():
            gb.write(os.path.join(stems_dir, k + '.wav'), v)
    mix = sum(B.values())
    info = {}
    y = master_chain(mix, report=info, **c['master'])
    if report:
        print('   master ' + '  '.join(f'{k} {v:.1f}' if isinstance(v, float) else f'{k} [{v}]' for k, v in info.items()), flush=True)
    return y, mix


# ------------------------------------------------------------------ lines (whole phrases rendered at once)
def acid(steps, step_s, cutoff, res=0.82, env_oct=2.6, decay=0.55, acc_decay=0.2, acc_oct=1.4, acc_db=5.0,
         gate=0.58, slide_s=0.06, drive=2.4, wet=0.65, square=False):
    """A 303-style line. steps: per 16th, (midi, accent, slide) or None for a rest.
    Gate ~58% of a step unless the note slides into the next one (then held, pitch glides over slide_s, no retrigger).
    Each new note retriggers a filter envelope (decay s; accented notes 0.2 s); accents add volume and push the
    cutoff through a ~147 ms smoother, so runs of accents climb. cutoff: Hz, scalar or per-sample array (the knob)."""
    N = len(steps)
    n = int(N * step_s * SR) + int(0.2 * SR)
    f = np.zeros(n)
    amp = np.zeros(n)
    fenv = np.zeros(n)
    acc = np.zeros(n)
    last_m = None
    prev_slide = False
    up, rel, dly = int(0.003 * SR), int(0.016 * SR), int(0.004 * SR)
    for i, st in enumerate(steps):
        a = int(i * step_s * SR)
        b = int((i + 1) * step_s * SR)
        if st is None:
            prev_slide = False
            continue
        m, ac, sl = st
        hz_ = gb.hz(m)
        if prev_slide and last_m is not None:
            L = min(int(slide_s * SR), b - a)
            f[a:a + L] = gb.hz(last_m) * (hz_ / gb.hz(last_m)) ** np.linspace(0, 1, L)
            f[a + L:b + int(step_s * SR)] = hz_
        else:
            f[a:b + int(step_s * SR)] = hz_
            # new note: retrigger the filter envelope from here
            L = n - a
            tt = t_(L)
            fenv[a:] = np.exp(-tt / (acc_decay if ac else decay))
        end = b if sl else a + int(gate * step_s * SR)
        s0 = a if prev_slide else a + dly
        seg = np.ones(max(0, end - s0))
        if not prev_slide and len(seg) > up:
            seg[:up] = np.linspace(0, 1, up)
        amp[s0:end] = np.maximum(amp[s0:end], seg)
        if not sl:
            r = min(rel, n - end)
            amp[end:end + r] = np.maximum(amp[end:end + r], np.linspace(1, 0, r))
        if ac:
            acc[a:a + int(0.03 * SR)] = 1.0
        last_m, prev_slide = m, sl
    # fill rests' frequency with the last note so the oscillator never jumps to 0 Hz
    nz = np.flatnonzero(f)
    f = np.interp(np.arange(n), nz, f[nz]) if len(nz) else np.full(n, 50.0)
    accs = onepole_lp_safe(acc, 1 / (2 * np.pi * 0.147))
    accs = accs / (accs.max() + 1e-9)
    f4 = np.repeat(f, 4)
    ph = np.cumsum(f4) / (SR * 4) % 1.0
    if square:
        duty = np.interp(np.repeat(f, 4), [40, 400], [0.71, 0.45])
        osc = np.where(ph < duty, 1.0, -1.0)
    else:
        osc = 2 * ph - 1
    src = gb.down4(osc)[:n]
    cut = np.broadcast_to(np.asarray(cutoff, float), (n,)) if np.ndim(cutoff) == 0 else np.pad(cutoff, (0, max(0, n - len(cutoff))), mode='edge')[:n]
    fc = np.clip(cut * 2 ** (env_oct * fenv + acc_oct * accs), 30, 9000)      # a 303's filter never opens all the way
    y = gb.svf(src, fc, res)
    y = gb.onepole_lp(y, 9000)                      # the ladder's extra pole, roughly
    g = amp * (1 + (lin(acc_db) - 1) * np.maximum(fenv, 0) * (accs > 0.05))
    y = y * g
    y = y / (np.abs(y).max() + 1e-9)
    y = wet * np.tanh(drive * y) / np.tanh(drive) + (1 - wet) * y
    return y


def onepole_lp_safe(x, fc):
    return gb.onepole_lp(np.asarray(x, float), fc)


def glide_line(notes, beat_s, n_total, glide=0.06, vib=0.12, vib_hz=5.5, voices=((0, -9, -0.35), (1, 9, 0.35)),
               cutoff=5200, drive=3.0, attack=0.006, release=0.05):
    """A mono legato lead (a 'dutch' style lead): notes = [(beat, midi, beats)], gliding between notes that touch.
    Saw and square voices detuned and spread; delayed vibrato; hard-driven; returns stereo (2, n_total)."""
    n = n_total
    f = np.zeros(n)
    gate = np.zeros(n)
    notes = sorted(notes)
    for j, (b, m, d) in enumerate(notes):
        a, e = int(b * beat_s * SR), int((b + d) * beat_s * SR)
        if a >= n:
            break
        e = min(e, n)
        touching = j > 0 and abs(notes[j - 1][0] + notes[j - 1][2] - b) < 1e-6
        if touching:
            pm = notes[j - 1][1]
            L = min(int(glide * SR), e - a)
            f[a:a + L] = gb.hz(pm) * (gb.hz(m) / gb.hz(pm)) ** np.linspace(0, 1, L)
            f[a + L:e] = gb.hz(m)
        else:
            f[a:e] = gb.hz(m)
        gate[a:e] = 1.0
    nz = np.flatnonzero(f)
    if not len(nz):
        return np.zeros((2, n))
    f = np.interp(np.arange(n), nz, f[nz])
    # vibrato that fades in after each note onset
    on = np.diff(np.concatenate([[0], gate])) > 0
    since = np.zeros(n)
    idx = np.maximum.accumulate(np.where(on, np.arange(n), 0))
    since = (np.arange(n) - idx) / SR
    f = f * 2 ** (vib / 12 * np.sin(2 * np.pi * vib_hz * t_(n)) * np.clip((since - 0.15) / 0.2, 0, 1))
    env = onepole_lp_safe(gate, 1 / (2 * np.pi * attack))
    env = np.minimum(env, onepole_lp_safe(gate, 1 / (2 * np.pi * release)) * 1.0 + gate)
    env = np.clip(env, 0, 1)
    out = np.zeros((2, n))
    for kind, cents, pan in voices:
        f4 = np.repeat(f * 2 ** (cents / 1200), 4)
        ph = (np.cumsum(f4) / (SR * 4) + 0.37 * kind) % 1.0
        osc = (2 * ph - 1) if kind == 0 else np.where(ph < 0.5, 1.0, -1.0)
        y = gb.down4(osc)[:n]
        y = np.tanh(drive * y) / np.tanh(drive)
        l, r = np.cos((pan + 1) * np.pi / 4) * np.sqrt(2), np.sin((pan + 1) * np.pi / 4) * np.sqrt(2)
        out += np.stack([y * l, y * r])
    out = eq(out * env / len(voices), ('lp', cutoff), ('lp', cutoff), ('hp', 180))
    return out


def mid_bass(m, dur, vel=1.0, cutoff=520, res=0.25, decay=0.28, sustain=0.25, env_oct=1.6, kind='saw', drive=2.2, hp_f=120):
    """Tech house mid bass: saw (or square) into a resonant low-pass with a decaying envelope (velocity opens it),
    high-passed so it leaves the sub alone, driven for harmonics. Pair it with sub() for the low end."""
    n = int(dur * SR)
    n4 = n * 4
    ph = _ph(gb.hz(m), n4, 0.0)
    osc = (2 * ph - 1) if kind == 'saw' else np.where(ph < 0.5, 1.0, -1.0)
    y = gb.down4(osc)[:n]
    t = t_(n)
    e = sustain + (1 - sustain) * np.exp(-t / decay)
    y = gb.svf(y, cutoff * 2 ** (env_oct * vel * e - env_oct * 0.5), res)
    y = np.tanh(drive * y / (np.abs(y).max() + 1e-9)) / np.tanh(drive)
    y = hp(y, hp_f, 4)
    return edge(y * (0.6 + 0.4 * vel), 0.002, 0.012)


def rumble(kick_mono, seconds=2.0, lp_f=200, drive=1.8):
    """Techno rumble: the kick into a fully wet reverb (input high-passed), driven, then low-passed hard"""
    src = hp(kick_mono, 120, 2)
    w = gb.reverb(src, seconds, 0.0, 2000).mean(0)
    w = np.tanh(drive * w / (np.abs(w).max() + 1e-9))
    return eq(w, ('lp', lp_f), ('lp', lp_f), ('lp', lp_f), ('hp', 32))


def reese_line(notes, beat_s, n_total, cents=35, noise_amt=0.25, cutoff=1300, res=0.2, lfo_hz=2.9, notch=500,
               drive=2.6, glide=0.05, hp_f=100):
    """A legato reese: two saws +-cents apart plus a little noise, a notch swept around `notch` Hz by an LFO,
    driven in the mids, high-passed above the sub (play the sub separately). notes = [(beat, midi, beats)]."""
    n = n_total
    f = np.zeros(n)
    gate = np.zeros(n)
    notes = sorted(notes)
    for j, (b, m, d) in enumerate(notes):
        a, e = int(b * beat_s * SR), min(int((b + d) * beat_s * SR), n)
        if a >= n:
            break
        touching = j > 0 and abs(notes[j - 1][0] + notes[j - 1][2] - b) < 1e-6
        if touching:
            pm = notes[j - 1][1]
            L = min(int(glide * SR), e - a)
            f[a:a + L] = gb.hz(pm) * (gb.hz(m) / gb.hz(pm)) ** np.linspace(0, 1, L)
            f[a + L:e] = gb.hz(m)
        else:
            f[a:e] = gb.hz(m)
        gate[a:e] = 1.0
    nz = np.flatnonzero(f)
    if not len(nz):
        return np.zeros(n)
    f = np.interp(np.arange(n), nz, f[nz])
    y = np.zeros(n)
    for k, c in enumerate((-cents, cents)):
        f4 = np.repeat(f * 2 ** (c / 1200), 4)
        ph = (np.cumsum(f4) / (SR * 4) + 0.5 * k) % 1.0
        y += gb.down4(2 * ph - 1)[:n]
    y = y / 2 + noise_amt * lp(noise(n), 3000) * 0.5
    t = t_(n)
    nf = notch * 2 ** (0.8 * np.sin(2 * np.pi * lfo_hz * t))
    y = y - gb.svf(y, nf, 0.55, 'bp') * 0.9              # a moving notch
    y = gb.svf(y, cutoff, res)
    env = np.clip(onepole_lp_safe(gate, 1 / (2 * np.pi * 0.004)), 0, 1)
    y = y * env
    y = np.tanh(drive * y / (np.abs(y).max() + 1e-9)) / np.tanh(drive)
    return hp(y, hp_f, 4)


def delayed(x, sec):
    d = int(sec * SR)
    return np.concatenate([np.zeros(d), x])


def sub_line(notes, beat_s, n_total, drive=1.4, glide=0.05, release=0.03):
    """A legato sine sub: notes = [(beat, midi, beats)]; touching notes glide, gaps get short fades"""
    n = n_total
    f = np.zeros(n)
    gate = np.zeros(n)
    notes = sorted(notes)
    for j, (b, m, d) in enumerate(notes):
        a, e = int(b * beat_s * SR), min(int((b + d) * beat_s * SR), n)
        if a >= n:
            break
        touching = j > 0 and abs(notes[j - 1][0] + notes[j - 1][2] - b) < 1e-6
        if touching:
            pm = notes[j - 1][1]
            L = min(int(glide * SR), e - a)
            f[a:a + L] = gb.hz(pm) * (gb.hz(m) / gb.hz(pm)) ** np.linspace(0, 1, L)
            f[a + L:e] = gb.hz(m)
        else:
            f[a:e] = gb.hz(m)
        gate[a:e] = 1.0
    nz = np.flatnonzero(f)
    if not len(nz):
        return np.zeros(n)
    f = np.interp(np.arange(n), nz, f[nz])
    y = np.tanh(drive * sine_glide(f, n)) / np.tanh(drive)
    env = np.clip(onepole_lp_safe(gate, 1 / (2 * np.pi * release / 3)), 0, 1)
    return y * env

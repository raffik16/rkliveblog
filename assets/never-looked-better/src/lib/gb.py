"""Groovebox: drums, synths, effects and mixing for the hook demos (numpy + ffmpeg, 44.1 kHz)."""
import subprocess
import numpy as np

SR = 44100
RNG = np.random.default_rng(7)


# ------------------------------------------------------------------ basics
def t_(n, sr=SR):
    return np.arange(n) / sr


def ff(x, filters, sr=SR, ch=1):
    cmd = ['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(sr), '-ac', str(ch), '-i', '-',
           '-af', filters, '-f', 'f32le', '-ac', str(ch), '-ar', str(sr), '-']
    data = np.asarray(x, np.float32)
    if ch == 2:
        data = data.T.copy()
    out = subprocess.run(cmd, input=data.tobytes(), capture_output=True, check=True).stdout
    y = np.frombuffer(out, np.float32).copy()
    return y.reshape(-1, 2).T.copy() if ch == 2 else y


def down4(x):
    """Render at 4x the rate, then come down with a proper anti-alias filter"""
    cmd = ['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR * 4), '-ac', '1', '-i', '-',
           '-af', 'aresample=%d:resampler=soxr' % SR, '-f', 'f32le', '-ac', '1', '-']
    out = subprocess.run(cmd, input=np.asarray(x, np.float32).tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32).copy()


def hz(m):
    return 440.0 * 2 ** ((np.asarray(m, float) - 69) / 12)


def note(name):
    """'A1' -> MIDI"""
    names = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7,
             'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}
    p = name[:-1] if name[-1].isdigit() and name[-2] != '-' else name[:-2]
    o = int(name[len(p):])
    return names[p] + 12 * (o + 1)


def env_ad(n, a, d, sr=SR, curve=1.0):
    t = t_(n, sr)
    e = np.where(t < a, t / max(a, 1e-6), np.exp(-(t - a) / max(d, 1e-6)))
    return e ** curve


def env_adsr(n, a, d, s, r, gate, sr=SR):
    t = t_(n, sr)
    e = np.where(t < a, t / max(a, 1e-6), s + (1 - s) * np.exp(-(t - a) / max(d, 1e-6)))
    rel = t >= gate
    if rel.any():
        g = e[np.argmax(rel) - 1] if np.argmax(rel) > 0 else s
        e[rel] = g * np.exp(-(t[rel] - gate) / max(r, 1e-6))
    return e


def noise(n):
    return RNG.standard_normal(n).astype(np.float64)


def sat(x, k=1.5):
    return np.tanh(k * x) / np.tanh(k)


def norm(x, to=0.9):
    return x / (np.abs(x).max() + 1e-9) * to


# ------------------------------------------------------------------ filters
def svf(x, cutoff, res=0.2, mode='lp', sr=SR):
    """Time-varying state-variable filter (TPT). cutoff: Hz, scalar or per-sample array."""
    n = len(x)
    fc = np.broadcast_to(np.asarray(cutoff, float), (n,))
    g = np.tan(np.pi * np.clip(fc, 20, sr * 0.45) / sr)
    k = 2 - 2 * np.clip(res, 0, 0.98)
    out = np.empty(n)
    ic1 = ic2 = 0.0
    lp = mode == 'lp'
    bp = mode == 'bp'
    for i in range(n):
        gi = g[i]
        a1 = 1 / (1 + gi * (gi + k))
        v3 = x[i] - ic2
        v1 = a1 * ic1 + gi * a1 * v3
        v2 = ic2 + gi * v1
        ic1 = 2 * v1 - ic1
        ic2 = 2 * v2 - ic2
        out[i] = v2 if lp else (v1 if bp else x[i] - k * v1 - v2)
    return out


def onepole_lp(x, fc, sr=SR):
    """One-pole lowpass, y = (1-a)x + a*y[-1], worked out 64 samples at a time"""
    a = np.exp(-2 * np.pi * fc / sr)
    x = np.asarray(x, float)
    n, B = len(x), 64
    xb = np.concatenate([x, np.zeros((-n) % B)]).reshape(-1, B)
    k = np.arange(B)
    d = k[:, None] - k[None, :]
    zs = xb @ np.where(d >= 0, (1 - a) * a ** np.maximum(d, 0), 0.0).T
    aB, last = a ** B, zs[:, -1]
    carry = np.empty(len(xb))
    s = 0.0
    for b in range(len(xb)):
        carry[b] = s
        s = last[b] + aB * s
    return (zs + carry[:, None] * a ** (k + 1)[None, :]).reshape(-1)[:n]


# ------------------------------------------------------------------ drums
def kick(kind='house', dur=None):
    p = dict(house=(48, 190, 0.035, 0.30, 0.5, 1.6), techno=(44, 170, 0.04, 0.42, 0.35, 2.4),
             boom=(52, 160, 0.03, 0.22, 0.7, 2.0), dnb=(50, 210, 0.03, 0.18, 0.6, 1.8),
             soft=(50, 140, 0.04, 0.25, 0.2, 1.2), moom=(50, 180, 0.03, 0.28, 0.5, 1.8))[kind]
    f0, f1, pd, ad, click, drive = p
    n = int((dur or ad * 5) * SR)
    t = t_(n)
    f = f0 + (f1 - f0) * np.exp(-t / pd)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / ad)
    cl = ff(noise(int(0.006 * SR)), 'highpass=f=2500') * np.exp(-t_(int(0.006 * SR)) / 0.0015)
    body[:len(cl)] += click * cl / (np.abs(cl).max() + 1e-9)
    y = sat(body, drive)
    y[:int(0.002 * SR)] *= np.linspace(0, 1, int(0.002 * SR))
    return norm(y, 0.95)


def k808(m, dur, glide=0.03, drive=2.2, decay=None):
    n = int(dur * SR)
    t = t_(n)
    f = hz(m) * (1 + 0.6 * np.exp(-t / glide))
    ph = 2 * np.pi * np.cumsum(f) / SR
    e = np.exp(-t / (decay or dur * 0.6))
    e[-int(0.02 * SR):] *= np.linspace(1, 0, int(0.02 * SR))
    return norm(sat(np.sin(ph) * e, drive), 0.9)


def snare(kind='house'):
    tone_f, td, nd, hp, mix = dict(house=(190, 0.05, 0.13, 900, 0.65), dnb=(230, 0.04, 0.16, 1500, 0.75),
                                  boom=(180, 0.07, 0.18, 700, 0.6), trap=(200, 0.05, 0.22, 1200, 0.7))[kind]
    n = int(0.5 * SR)
    t = t_(n)
    tone = np.sin(2 * np.pi * tone_f * t * (1 + 0.3 * np.exp(-t / 0.01))) * np.exp(-t / td)
    nz = ff(noise(n), f'highpass=f={hp},lowpass=f=11000') * np.exp(-t / nd)
    nz /= np.abs(nz).max() + 1e-9
    return norm(sat((1 - mix) * tone + mix * nz, 1.4), 0.9)


def clap(tail=0.14):
    n = int(0.6 * SR)
    t = t_(n)
    e = np.zeros(n)
    for k, off in enumerate([0, 0.011, 0.022, 0.031]):
        tt = t - off
        e += np.where(tt >= 0, np.exp(-np.maximum(tt, 0) / (0.006 if k < 3 else tail)), 0)
    y = ff(noise(n) * e, 'bandpass=f=1600:t=q:w=0.9,highpass=f=600')
    return norm(sat(y / (np.abs(y).max() + 1e-9), 1.3), 0.85)


_METAL = [205.3, 304.4, 369.6, 522.7, 540.0, 800.0]


def hat(open_=False, tone=0.35):
    n = int((0.45 if open_ else 0.08) * SR)
    t = t_(n)
    metal = sum(np.sign(np.sin(2 * np.pi * f * 1.9 * t)) for f in _METAL)
    y = ff(noise(n) * (1 - tone) + metal / 6 * tone, 'highpass=f=7000,highpass=f=7000')
    y *= np.exp(-t / (0.16 if open_ else 0.022))
    return norm(y, 0.6)


def shaker():
    n = int(0.12 * SR)
    t = t_(n)
    y = ff(noise(n), 'bandpass=f=6500:t=q:w=0.8') * np.minimum(t / 0.012, 1) * np.exp(-t / 0.035)
    return norm(y, 0.5)


def rim():
    n = int(0.08 * SR)
    t = t_(n)
    y = (np.sin(2 * np.pi * 1750 * t) * 0.6 + np.sin(2 * np.pi * 520 * t)) * np.exp(-t / 0.012)
    return norm(sat(y, 2), 0.7)


def tom(f=180, d=0.16):
    n = int(0.5 * SR)
    t = t_(n)
    y = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.25 * np.exp(-t / 0.02))) / SR) * np.exp(-t / d)
    return norm(y, 0.8)


def crash(d=1.4):
    n = int(d * 1.6 * SR)
    t = t_(n)
    y = ff(noise(n), 'highpass=f=3500,lowpass=f=14000') * np.exp(-t / (d * 0.45))
    return norm(y, 0.5)


def riser(dur, f_lo=300, f_hi=9000):
    n = int(dur * SR)
    t = t_(n)
    cut = f_lo * (f_hi / f_lo) ** (t / dur)
    y = svf(noise(n), cut, 0.5, 'bp') * (t / dur) ** 1.5
    return norm(y, 0.6)


def downlifter(dur=1.5):
    n = int(dur * SR)
    t = t_(n)
    y = svf(noise(n), 8000 * (200 / 8000) ** (t / dur), 0.3) * np.exp(-t / (dur * 0.4))
    sub = np.sin(2 * np.pi * np.cumsum(70 * (30 / 70) ** (t / dur)) / SR) * np.exp(-t / (dur * 0.5))
    z = 0.6 * y / (np.abs(y).max() + 1e-9) + sub
    z[-int(n * 0.2):] *= np.linspace(1, 0, int(n * 0.2)) ** 2
    return norm(z, 0.8)


def crackle(n):
    y = np.zeros(n)
    idx = RNG.integers(0, n, n // 900)
    y[idx] = RNG.standard_normal(len(idx)) * 0.5
    y = ff(y, 'highpass=f=1500,lowpass=f=9000')
    hiss = ff(noise(n), 'highpass=f=3000,lowpass=f=12000') * 0.015
    return y + hiss


# ------------------------------------------------------------------ oscillators (rendered at 4x, then filtered down)
def _osc(kind, f, n4, detune=0.0, phase=None):
    ph = (phase if phase is not None else RNG.random()) + np.cumsum(np.broadcast_to(f * (1 + detune), (n4,))) / (SR * 4)
    ph = ph % 1.0
    if kind == 'saw':
        return 2 * ph - 1
    if kind == 'square':
        return np.where(ph < 0.5, 1.0, -1.0)
    if kind == 'tri':
        return 4 * np.abs(ph - 0.5) - 1
    return np.sin(2 * np.pi * ph)


def voice(kind, m, dur, voices=1, spread=0.0, glide_from=None, glide=0.05):
    """A band-limited oscillator stack at MIDI note m for dur seconds"""
    n4 = int(dur * SR * 4)
    f = np.full(n4, hz(m))
    if glide_from is not None:
        t = np.arange(n4) / (SR * 4)
        f = hz(m) * (hz(glide_from) / hz(m)) ** np.exp(-t / glide)
    y = np.zeros(n4)
    for v in range(voices):
        d = 0 if voices == 1 else spread * (2 * v / (voices - 1) - 1)
        y += _osc(kind, f, n4, d)
    return down4(y / max(1, voices) ** 0.7)


def fm_keys(m, dur, bright=1.0, bell=0.25):
    """Electric-piano-ish FM tone"""
    n = int(dur * SR)
    t = t_(n)
    f = hz(m)
    idx = bright * 2.2 * np.exp(-t / 0.35)
    tone = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t))
    tine = bell * np.sin(2 * np.pi * f * 14 * t) * np.exp(-t / 0.05)
    e = np.exp(-t / 1.6) * np.minimum(t / 0.003, 1)
    return (tone + tine) * e


def pluck(m, dur, bright=1.0):
    n = int(dur * SR)
    t = t_(n)
    f = hz(m)
    idx = bright * 3 * np.exp(-t / 0.08)
    y = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * 2 * f * t)) * np.exp(-t / 0.35)
    return y * np.minimum(t / 0.002, 1)


# ------------------------------------------------------------------ sequencing
class Track:
    """A stereo buffer you drop sounds into at times in beats."""

    def __init__(self, bpm, bars, swing=0.0, beats_per_bar=4, tail=4.0):
        self.bpm, self.beat = bpm, 60 / bpm
        self.bar = beats_per_bar * self.beat
        self.n = int((bars * self.bar + tail) * SR)
        self.swing = swing
        self.buses = {}

    def time(self, beat):
        """Beats -> seconds, with swing on the off 16ths"""
        sixteenth = beat * 4
        frac = sixteenth - np.floor(sixteenth)
        if self.swing and abs(frac) < 1e-6 and int(round(sixteenth)) % 2 == 1:
            beat += self.swing * 0.25
        return beat * self.beat

    def bus(self, name):
        if name not in self.buses:
            self.buses[name] = np.zeros((2, self.n))
        return self.buses[name]

    def add(self, bus, beat, sound, gain=1.0, pan=0.0, sec=None):
        b = self.bus(bus)
        i = int(((sec if sec is not None else self.time(beat))) * SR)
        if i >= self.n or i < -len(sound if np.ndim(sound) == 1 else sound[0]):
            return
        if np.ndim(sound) == 1:
            l, r = np.cos((pan + 1) * np.pi / 4) * np.sqrt(2), np.sin((pan + 1) * np.pi / 4) * np.sqrt(2)
            sound = np.stack([sound * l, sound * r])
        s0 = max(0, -i)
        i = max(i, 0)
        m = min(sound.shape[1] - s0, self.n - i)
        b[:, i:i + m] += sound[:, s0:s0 + m] * gain

    def pattern(self, bus, sound, steps, bars, gain=1.0, pan=0.0, start_bar=0, vel=None, every=16):
        """steps: string of 16 chars per bar, 'x' hit, 'o' soft hit, '.' rest"""
        for bar in range(start_bar, start_bar + bars):
            for k, c in enumerate(steps):
                if c in 'xXo':
                    g = gain * (0.55 if c == 'o' else 1.15 if c == 'X' else 1.0)
                    if vel is not None:
                        g *= vel(bar, k)
                    self.add(bus, bar * 4 + k * 4 / every, sound, g, pan)


# ------------------------------------------------------------------ effects
def reverb(x, seconds=2.2, pre=0.02, bright=7000, seed=3, mix=1.0):
    """Stereo noise-burst convolution reverb of a mono or stereo signal; returns the wet signal"""
    rng = np.random.default_rng(seed)
    mono = x if np.ndim(x) == 1 else x.mean(0)
    L = int(seconds * 1.3 * SR)
    t = t_(L)
    dec = np.exp(-t * 6.9 / seconds)
    out = []
    size = 1 << int(np.ceil(np.log2(len(mono) + L + int(pre * SR))))
    spec = np.fft.rfft(mono, size)
    for _ in range(2):
        h = np.concatenate([np.zeros(int(pre * SR)), rng.standard_normal(L) * dec])
        h *= np.minimum(np.arange(len(h)) / (0.004 * SR), 1)
        out.append(np.fft.irfft(spec * np.fft.rfft(h, size), size)[:len(mono)])
    y = np.stack(out)
    y = ff(y, f'highpass=f=200,lowpass=f={bright}', ch=2)
    return y / (np.abs(y).max() + 1e-9) * np.abs(mono).max() * 0.7 * mix


def delay(x, seconds, feedback=0.45, repeats=6, pingpong=True, dark=0.85):
    mono = x if np.ndim(x) == 1 else x.mean(0)
    d = int(seconds * SR)
    out = np.zeros((2, len(mono)))
    rep = mono.copy()
    for k in range(1, repeats + 1):
        rep = np.concatenate([np.zeros(d), rep[:-d]]) * feedback
        rep = onepole_lp(rep, 9000 * dark ** k)
        if pingpong:
            out[k % 2] += rep
        else:
            out += rep
    return out


def pump(n, beats_sec, depth=0.8, release=0.18, attack=0.004):
    """Sidechain gain curve that ducks at each time in beats_sec"""
    g = np.ones(n)
    t = t_(n)
    for s in beats_sec:
        i = int(s * SR)
        if i >= n:
            continue
        tt = t[i:] - s
        duck = depth * np.where(tt < attack, tt / attack, np.exp(-(tt - attack) / release))
        g[i:] = np.minimum(g[i:], 1 - duck)
    return g


def stereo(x, width=0.0):
    if np.ndim(x) == 2:
        return x
    return np.stack([x, x])


def widen(x, ms=12, amount=0.5):
    """Haas widening of a mono signal into stereo"""
    d = int(ms / 1000 * SR)
    x = np.concatenate([x, np.zeros(d)])          # keep the delayed copy's tail: cutting it left a step at the end
    r = np.concatenate([np.zeros(d), x[:-d]])
    return np.stack([x, (1 - amount) * x + amount * r])


# ------------------------------------------------------------------ mixdown
def master(mix, target_lufs=-10.0, ceiling=0.891):
    """Glue compression, loudness to target, limiter. mix: (2, n)"""
    y = ff(mix, 'acompressor=threshold=0.25:ratio=2:attack=10:release=150:makeup=1', ch=2)
    meas = subprocess.run(['ffmpeg', '-v', 'info', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-',
                           '-af', 'ebur128', '-f', 'null', '-'], input=y.T.astype(np.float32).tobytes(),
                          capture_output=True).stderr.decode()
    import re
    lufs = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', meas)[-1])
    y *= 10 ** ((target_lufs - lufs) / 20)
    y = ff(y, f'alimiter=limit={ceiling}:attack=3:release=50:level=false:latency=1', ch=2)
    return y


def write(path, y):
    data = np.asarray(y, np.float32)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-',
                    '-c:a', 'pcm_f32le', path], input=data.T.copy().tobytes(), check=True)

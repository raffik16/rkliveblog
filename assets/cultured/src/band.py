"""The band for Cultured: acoustic and vintage instruments, all synthesized (no samples), numpy and ffmpeg.

Plucked strings are Karplus-Strong models (a noise burst running round a tuned delay line with a gentle
low-pass in the loop), worked a whole period at a time so they are fast. The accordion is reeds (narrow
pulse waves, detuned against each other for the musette's beating) through a reed-chamber resonance. The
brushes are noise moved the way a brush moves. Everything returns mono arrays at 44.1 kHz unless it says
stereo.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NLB = os.path.join(HERE, '..', '..', 'never-looked-better', 'src')
sys.path.insert(0, os.path.join(NLB, 'lib'))
import numpy as np  # noqa: E402
import gb  # noqa: E402
import studio  # noqa: E402

SR = gb.SR
RNG = np.random.default_rng(11)


def t_(n):
    return np.arange(n) / SR


def edge(y, a=0.002, r=0.01):
    return studio.edge(y, a, r)


def norm(y, to=0.9):
    return gb.norm(y, to)


# ------------------------------------------------------------------ plucked strings
def ks(f, dur, bright=0.5, decay=3.0, excite=None, pick=0.15, seed=0):
    """Karplus-Strong string at f Hz for dur seconds. bright: 0 dark (a fat finger) .. 1 bright (a pick);
    decay: seconds for the string to fall 60 dB at its fundamental; pick: where along the string it is
    plucked (a comb on the excitation: 0.5 is the middle, hollow; small is near the bridge, twangy)."""
    n = int(dur * SR)
    P = SR / f
    S = 0.5                                             # the loop filter: (1-S) + S z^-1, half a sample of delay
    Pi = int(np.floor(P - S))
    fr = P - S - Pi
    taps = np.array([(1 - S) * (1 - fr), (1 - S) * fr + S * (1 - fr), S * fr])
    g = 10 ** (-3 / (decay * f))                        # loss per trip round the loop
    rng = np.random.default_rng(int(seed) + int(f * 7))
    L = Pi + 3
    ex = excite if excite is not None else rng.uniform(-1, 1, L)
    ex = ex[:L] if len(ex) >= L else np.pad(ex, (0, L - len(ex)))
    k = max(1, int(pick * Pi))                          # pluck position: the reflection from the near end cancels
    ex = ex - np.concatenate([np.zeros(k), ex[:-k]])
    ex = gb.onepole_lp(ex, 300 + 9000 * bright ** 1.5) if bright < 0.98 else ex     # how bright the pluck is
    y = np.zeros(n + L + 4)
    y[:L] = ex
    i = L
    while i < n:
        m = min(Pi, n - i)
        src0 = i - Pi
        y[i:i + m] += g * (taps[0] * y[src0:src0 + m] + taps[1] * y[src0 - 1:src0 - 1 + m] + taps[2] * y[src0 - 2:src0 - 2 + m])
        i += m
    y = y[:n]
    return y / (np.abs(y).max() + 1e-9)


def body(y, peaks, q=2.5):
    """Add an instrument body's resonances: peaks [(Hz, dB)]"""
    return studio.eq(y, *[('peak', f, q, g) for f, g in peaks])


def mandolin(m, dur, vel=0.8, seed=0):
    """A mandolin course: two steel strings a few cents apart, picked near the bridge, a small bright body"""
    f = gb.hz(m)
    a = ks(f * 2 ** (2.5 / 1200), dur + 0.05, 0.85, 1.2, pick=0.11, seed=seed)
    b = ks(f * 2 ** (-2.5 / 1200), dur + 0.05, 0.85, 1.25, pick=0.13, seed=seed + 1)
    y = (a + b) * 0.5
    y = body(y, [(520, 3.0), (1300, 2.0), (3100, 2.5)], 2.0)
    y = studio.eq(y, ('hp', 180))
    n = int(dur * SR)
    return edge(y[:n] * vel, 0.0005, 0.02)


_PLUCKS = {}


def pluck_cached(m, length, seed):
    key = (m, round(length, 3), seed)
    if key not in _PLUCKS:
        _PLUCKS[key] = mandolin(m, length, 1.0, seed)
    return _PLUCKS[key]


def tremolo(m, dur, rate_hz, vel=0.7, seed=0, swell=0.15):
    """The mandolin's tremolo: the course picked up and down, fast, for as long as the note lasts"""
    n = int(dur * SR)
    out = np.zeros(n + int(0.6 * SR))
    step = 1.0 / rate_hz
    k = 0
    t = 0.0
    while t < dur:
        v = vel * (0.82 if k % 2 else 1.0) * (1 + 0.08 * RNG.standard_normal()) * min(1.0, 0.55 + t / max(swell, 1e-3) * 0.45)
        tt = t + RNG.normal(0, 0.003)
        y = pluck_cached(m, 0.25, k % 4) * v
        i = max(0, int(tt * SR))
        out[i:i + len(y)] += y[:len(out) - i]
        t += step
        k += 1
    y = out[:n + int(0.3 * SR)]
    r = int(0.25 * SR)
    y[-r:] *= np.linspace(1, 0, r)
    return y


def upright(m, dur, vel=0.85, seed=0):
    """Pizzicato double bass: a fat finger in the middle of a gut-ish string, the thump of the body, a little
    finger noise. Dark and woody; the note dies under the next one"""
    f = gb.hz(m)
    y = ks(f, dur + 0.2, 0.22, 1.6, pick=0.32, seed=seed)
    n = len(y)
    t = t_(n)
    thump = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.09) * 0.6
    fn = studio.bp(gb.noise(n), 1400, 1.2) * np.exp(-t / 0.012) * 0.12
    y = y + thump + fn
    y = body(y, [(95, 3.0), (180, 2.0), (700, -3.0), (1500, 1.5)], 1.6)
    g = int(dur * SR)
    if g < n:
        y[g:] *= np.exp(-np.arange(n - g) / (0.05 * SR))
    return edge(norm(y * vel, 0.9 * vel), 0.001, 0.03)


def slap(m, dur, kind='thumb', vel=1.0, seed=0):
    """Slap bass: the thumb (a bright smack of the string on the last fret, a round low note under it) or the
    pop (the string snapped off the fingerboard: very bright and short), or a dead note (the left hand damping:
    all click, no note)"""
    f = gb.hz(m)
    n = int((dur + 0.15) * SR)
    t = t_(n)
    if kind == 'dead':
        y = studio.bp(gb.noise(n), 900, 1.0) * np.exp(-t / 0.012) + 0.5 * np.sin(2 * np.pi * f * t) * np.exp(-t / 0.03)
        return edge(norm(y, 0.5 * vel), 0.0005, 0.01)
    bright, dec = (0.95, 0.9) if kind == 'pop' else (0.75, 1.4)
    y = ks(f, dur + 0.15, bright, dec, pick=0.06 if kind == 'pop' else 0.2, seed=seed)
    click = studio.hp(gb.noise(n), 2500, 2) * np.exp(-t / (0.004 if kind == 'pop' else 0.006))
    fret = np.sign(np.sin(2 * np.pi * f * 4.07 * t)) * np.exp(-t / 0.015) * 0.15
    y = y + (0.55 if kind == 'pop' else 0.35) * click + fret
    if kind == 'thumb':
        y = y + 0.7 * np.sin(2 * np.pi * f * t) * np.exp(-t / 0.35)
    g = int(dur * SR)
    if g < n:
        y[g:] *= np.exp(-np.arange(n - g) / (0.02 * SR))
    y = body(y, [(110, 2.0), (800, 2.5 if kind == 'pop' else 1.0), (2500, 3.0)], 1.5)
    return edge(np.tanh(1.4 * norm(y, 1.0)) * vel, 0.0005, 0.01)


def guitar_note(m, dur, bright=0.7, mute=0.0, seed=0):
    """One guitar string: steel, picked; mute 0..1 is the palm on the strings (shorter, duller, a thud)"""
    f = gb.hz(m)
    dec = 2.2 * (1 - mute) + 0.06 * mute
    y = ks(f, dur + 0.1, bright * (1 - 0.5 * mute), dec, pick=0.14, seed=seed)
    n = len(y)
    g = int(dur * SR)
    if g < n:
        y[g:] *= np.exp(-np.arange(n - g) / (0.015 * SR))
    return y


GUITAR_OPEN = [40, 45, 50, 55, 59, 64]


def strum(chord, dur, down=True, spread=0.012, bright=0.7, mute=0.0, vel=1.0, seed=0, strings=None):
    """A strum across the strings: chord is a list of MIDI notes (low to high); down strums hit low first"""
    notes = list(chord) if strings is None else list(strings)
    order = notes if down else notes[::-1]
    n = int((dur + 0.15) * SR)
    out = np.zeros(n + int(spread * len(order) * SR) + 10)
    for k, m in enumerate(order):
        y = guitar_note(m, dur - k * spread, bright, mute, seed + k)
        i = int(k * spread * SR * (1 + 0.15 * RNG.standard_normal()))
        i = max(0, i)
        v = vel * (0.85 + 0.15 * (k / max(1, len(order) - 1) if down else 1 - k / max(1, len(order) - 1)))
        out[i:i + len(y)] += y[:len(out) - i] * v
    y = body(out[:n], [(110, 2.0), (220, 1.5), (2500, 2.0)], 1.5)
    return edge(y / max(1.0, len(order) ** 0.6), 0.0008, 0.01)


def scratch(dur=0.06, vel=0.6, seed=0):
    """The funk 'chick': every string muted by the fretting hand, strummed: noise with a woody pitch"""
    n = int((dur + 0.05) * SR)
    t = t_(n)
    y = studio.bp(gb.noise(n), 1800, 0.9) * np.exp(-t / 0.012)
    for f in (330, 440, 587):
        y += 0.25 * np.sin(2 * np.pi * f * t + RNG.random()) * np.exp(-t / 0.01)
    return edge(norm(y, 0.6 * vel), 0.0005, 0.01)


def wah(x, cutoff, q=6.0):
    """The wah pedal: a resonant band-pass whose centre follows cutoff (Hz, per sample), mixed with a
    little dry"""
    y = gb.svf(x, cutoff, 1 - 0.5 / q, 'bp')
    return 0.85 * y / (np.abs(y).max() + 1e-9) * (np.abs(x).max() + 1e-9) * 2.2 + 0.15 * x


def autowah(x, attack=3, release=90, lo=380, hi=2400):
    """Envelope-followed wah: the harder the strum, the further the pedal opens"""
    e = studio.follower(x, attack, release)
    e = e / (np.percentile(e[e > 1e-4], 95) + 1e-9) if (e > 1e-4).any() else e
    return wah(x, lo * (hi / lo) ** np.clip(e, 0, 1))


def chorus(x, depth_ms=3.0, rate=0.8, mix=0.5, base_ms=12.0):
    """A stereo chorus (the new wave guitar, the Italo synths): two modulated delays, opposite phases"""
    n = len(x)
    t = t_(n)
    out = []
    for ph in (0.0, np.pi):
        d = (base_ms + depth_ms * np.sin(2 * np.pi * rate * t + ph)) / 1000 * SR
        idx = np.clip(np.arange(n) - d, 0, n - 1)
        i0 = idx.astype(int)
        fr = idx - i0
        i1 = np.minimum(i0 + 1, n - 1)
        out.append((1 - mix) * x + mix * (x[i0] * (1 - fr) + x[i1] * fr))
    return np.stack(out)


# ------------------------------------------------------------------ the accordion
def reeds(m, dur, tune=(0.0, 13.0), duty=0.28, chamber=(1100, 2600), bright=1.0, attack=0.03, release=0.06, swell=0.0, seed=0):
    """Accordion reeds: one narrow pulse per reed, each reed a few cents off the others (the musette: the
    beating is the sound), through the reed chamber's resonances, with the bellows' attack and release"""
    n = int((dur + release) * SR)
    n4 = n * 4
    rng = np.random.default_rng(int(seed + m))
    y = np.zeros(n4)
    for c in tune:
        f = gb.hz(m) * 2 ** (c / 1200)
        ph = (rng.random() + np.cumsum(np.full(n4, f)) / (SR * 4)) % 1.0
        y += np.where(ph < duty, 1.0, 0.0) - duty
    y = gb.down4(y / len(tune))[:n]
    lo_, hi_ = chamber
    y = studio.eq(y, ('peak', lo_, 1.2, 4.0 * bright), ('peak', hi_, 1.6, 2.5 * bright), ('lp', 7000 if bright > 0.6 else 4000), ('hp', 90))
    t = t_(n)
    e = np.minimum(t / attack, 1) * (1 + swell * np.minimum(t / max(dur, 1e-3), 1))
    g = int(dur * SR)
    e[g:] *= np.exp(-np.arange(n - g) / (release / 3 * SR))
    return edge(y * e, 0.002, 0.01)


def accordion(notes, dur, musette=True, gain=1.0, swell=0.0, seed=0):
    """Right hand: a note or a chord of them, musette tuning (three reeds: one in tune, one sharp, one flat)"""
    tune = (0.0, 14.0, -12.0) if musette else (0.0, 5.0)
    y = sum(reeds(m, dur, tune, seed=seed + k, swell=swell) for k, m in enumerate(notes)) / max(1, len(notes)) ** 0.7
    return y * gain


def stradella(root, dur, kind='bass'):
    """Left hand: a bass button (low, reedy, rounder) or a chord button (three reeds an octave up, short)"""
    if kind == 'bass':
        y = reeds(root, dur, (0.0, 4.0), duty=0.4, chamber=(300, 900), bright=0.5, attack=0.012, release=0.05)
        y += 0.5 * np.sin(2 * np.pi * gb.hz(root) * t_(len(y))) * np.minimum(t_(len(y)) / 0.01, 1) * np.exp(-t_(len(y)) / (dur * 2))
        return edge(y, 0.002, 0.02)
    return reeds(root, dur, (0.0, 6.0), duty=0.32, chamber=(800, 2200), bright=0.7, attack=0.008, release=0.04)


def stradella_chord(notes, dur):
    return sum(stradella(m, dur, 'chord') for m in notes) / len(notes) ** 0.7


# ------------------------------------------------------------------ percussion
def tambourine(kind='hit', vel=1.0):
    """Jingles: pairs of small cymbals, inharmonic and bright, and the skin's slap on a hit"""
    n = int(0.35 * SR)
    t = t_(n)
    jingles = sum(np.sin(2 * np.pi * f * t + RNG.random()) * np.exp(-t / d) for f, d in
                  ((5240, 0.09), (6610, 0.07), (7930, 0.06), (9480, 0.05), (11200, 0.04)))
    nz = studio.hp(gb.noise(n), 6000) * np.exp(-t / (0.05 if kind == 'hit' else 0.03))
    y = 0.5 * jingles / 5 + nz * 0.5
    if kind == 'hit':
        y += 0.4 * studio.bp(gb.noise(n), 400, 1.0) * np.exp(-t / 0.015)
    if kind == 'shake':
        y *= np.minimum(t / 0.015, 1)
    return edge(norm(y, 0.6 * vel), 0.0005, 0.02)


def tok(f=320, vel=1.0):
    """The cheese hammer on a wheel: a short knock with a hollow ring (the wheel is the drum)"""
    n = int(0.3 * SR)
    t = t_(n)
    y = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.05) + 0.5 * np.sin(2 * np.pi * f * 2.31 * t) * np.exp(-t / 0.025)
    y += 0.6 * studio.bp(gb.noise(n), 2200, 1.5) * np.exp(-t / 0.003)
    return edge(norm(np.tanh(1.5 * y), 0.8 * vel), 0.0003, 0.02)


def clink():
    """Two glasses: a few high, inharmonic partials ringing out"""
    n = int(1.2 * SR)
    t = t_(n)
    y = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in
            ((2780, 1.0, 0.45), (3950, 0.7, 0.35), (5320, 0.5, 0.25), (7410, 0.3, 0.15), (2810, 0.8, 0.5)))
    y += 0.3 * studio.hp(gb.noise(n), 4000) * np.exp(-t / 0.002)
    return edge(norm(y, 0.6), 0.0003, 0.1)


def drip(f=1400, vel=1.0):
    """A drop of water from a cave ceiling: a short bubble-like chirp, rising"""
    n = int(0.12 * SR)
    t = t_(n)
    ff_ = f * (1 + 1.6 * np.minimum(t / 0.02, 1))
    y = np.sin(2 * np.pi * np.cumsum(ff_) / SR) * np.exp(-t / 0.018) * np.minimum(t / 0.001, 1)
    return edge(norm(y, 0.5 * vel), 0.0003, 0.01)


def brush_sweep(dur, beat_s, vel=1.0):
    """The left brush circling on the snare: noise in the wires' band, louder as the brush moves fastest
    (twice a beat) and never stopping"""
    n = int(dur * SR)
    t = t_(n)
    y = studio.bp(gb.noise(n), 4200, 0.5) + 0.4 * studio.bp(gb.noise(n), 1800, 0.8)
    swish = 0.55 + 0.45 * np.sin(2 * np.pi * t / beat_s - np.pi / 2) ** 2
    return y * swish * 0.25 * vel


def brush_tap(vel=1.0):
    """The right brush slapping the snare: a wide, soft splash"""
    n = int(0.3 * SR)
    t = t_(n)
    y = studio.bp(gb.noise(n), 3500, 0.6) * np.exp(-t / 0.06) + 0.3 * np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.03)
    return edge(norm(y, 0.7 * vel), 0.002, 0.02)


def brush_ride(vel=1.0):
    return studio.ride(0.5, 4800) * 0.5 * vel


def soft_kick(vel=1.0):
    return studio.kick(52, decay=0.18, click=0.05, knock=0.2, drive=1.1) * 0.8 * vel


def simmons(f=180, dur=0.5):
    """An electronic tom: a sine falling in pitch with a burst of noise on top"""
    n = int(dur * SR)
    t = t_(n)
    y = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.7 * np.exp(-t / 0.06))) / SR) * np.exp(-t / (dur * 0.35))
    y += 0.25 * studio.bp(gb.noise(n), 2500, 0.8) * np.exp(-t / 0.03)
    return edge(norm(np.tanh(1.3 * y), 0.85), 0.0005, 0.03)


# ------------------------------------------------------------------ keys and horns
def organ(notes, dur, vib=0.25, bright=1.0, perc=0.0):
    """A combo organ: square and narrow-pulse tones at 8' and 4', a fast vibrato, a reedy, nasal top"""
    n = int((dur + 0.04) * SR)
    n4 = n * 4
    t4 = np.arange(n4) / (SR * 4)
    y = np.zeros(n4)
    for m in notes:
        f = gb.hz(m) * 2 ** (vib / 12 * 0.35 * np.sin(2 * np.pi * 6.8 * t4))
        ph = np.cumsum(f) / (SR * 4) % 1.0
        ph2 = np.cumsum(2 * f) / (SR * 4) % 1.0
        y += np.where(ph < 0.5, 1.0, -1.0) * 0.6 + (np.where(ph2 < 0.25, 1.0, 0.0) - 0.25) * 0.5
    y = gb.down4(y / len(notes))[:n]
    y = studio.eq(y, ('peak', 1600, 1.0, 3.0 * bright), ('lp', 6500), ('hp', 150))
    t = t_(n)
    e = np.minimum(t / 0.004, 1)
    g = int(dur * SR)
    e[g:] *= np.exp(-np.arange(n - g) / (0.008 * SR))
    if perc:
        y = y + perc * np.sin(2 * np.pi * gb.hz(notes[-1]) * 3 * t) * np.exp(-t / 0.08)
    return edge(y * e, 0.002, 0.008)


def muted_trumpet(notes, beat_s, n_total, gain=1.0):
    """A trumpet in a harmon mute, legato: notes [(beat, midi, beats)]. Thin, nasal, buzzing, a slow vibrato"""
    y = studio.glide_line(notes, beat_s, n_total, glide=0.05, vib=0.18, vib_hz=5.0, voices=((0, 0, 0.0), (0, 4, 0.0)),
                          cutoff=6000, drive=1.6, attack=0.03, release=0.08).mean(0)
    y = studio.eq(y, ('hp', 600), ('peak', 1700, 2.5, 9.0), ('peak', 3400, 2.0, 4.0), ('lp', 5500))
    return y * gain


def clarinet(notes, beat_s, n_total, gain=1.0):
    """A clarinet: odd harmonics (a square at heart), breathy, a gentle vibrato"""
    n = n_total
    f = np.zeros(n)
    gate = np.zeros(n)
    for b, m, d in notes:
        a, e = int(b * beat_s * SR), min(int((b + d) * beat_s * SR), n)
        f[a:e] = gb.hz(m)
        gate[a:e] = 1.0
    nz = np.flatnonzero(f)
    if not len(nz):
        return np.zeros(n)
    f = np.interp(np.arange(n), nz, f[nz])
    f = gb.onepole_lp(f, 25)
    f = f * 2 ** (0.12 / 12 * np.sin(2 * np.pi * 5.2 * t_(n)))
    ph = np.cumsum(f) / SR % 1.0
    y = np.sin(2 * np.pi * ph) + 0.33 * np.sin(6 * np.pi * ph) + 0.15 * np.sin(10 * np.pi * ph)
    y += 0.05 * studio.bp(gb.noise(n), 2500, 0.8)
    env = np.clip(gb.onepole_lp(gate, 12), 0, 1)
    return studio.eq(y * env, ('lp', 4500), ('hp', 140)) * gain


def poly(notes, dur, cutoff=3800, attack=0.006, release=0.25, detune=0.009, voices=3, env_decay=0.4, sustain=0.6):
    """The Italo poly synth: detuned saws per note, a low-pass that closes from bright to warm, stereo chorus"""
    n = int((dur + release) * SR)
    y = sum(gb.voice('saw', m, dur + release, voices, detune)[:n] for m in notes) / len(notes)
    t = t_(n)
    y = gb.svf(y, cutoff * (sustain + (1 - sustain) * np.exp(-t / env_decay)), 0.2)
    e = np.minimum(t / attack, 1)
    g = int(dur * SR)
    e[g:] *= np.exp(-np.arange(n - g) / (release / 3 * SR))
    return chorus(edge(y * e, 0.002, 0.01), 4.0, 0.6, 0.5)


def arp_note(m, dur, cutoff=2600):
    """One step of the arpeggiator: a square pluck"""
    n = int(dur * SR)
    y = gb.voice('square', m, dur, 2, 0.004)[:n]
    t = t_(n)
    y = gb.svf(y, 400 + cutoff * np.exp(-t / 0.06), 0.35)
    return edge(y * np.exp(-t / (dur * 0.9)), 0.001, 0.01)


def octave_bass(m, dur, cutoff=900, vel=1.0):
    """The Italo bass: one step of the octave line, a saw through a snappy low-pass, a sine underneath"""
    n = int(dur * SR)
    y = gb.voice('saw', m, dur, 2, 0.003)[:n]
    t = t_(n)
    y = gb.svf(y, 160 + cutoff * vel * np.exp(-t / 0.05), 0.4)
    y = y + 0.6 * np.sin(2 * np.pi * gb.hz(m) * t)
    return edge(np.tanh(1.6 * y) * (0.7 + 0.3 * vel), 0.001, 0.008)


def picked_bass(m, dur, vel=1.0, mute=0.3, seed=0):
    """A bass guitar played with a pick (new wave): bright attack, a little palm mute"""
    f = gb.hz(m)
    y = ks(f, dur + 0.1, 0.8, 1.6 * (1 - mute) + 0.15 * mute, pick=0.12, seed=seed)
    n = len(y)
    t = t_(n)
    y = y + 0.5 * np.sin(2 * np.pi * f * t) * np.exp(-t / (0.25 * (1 - mute) + 0.05))
    g = int(dur * SR)
    if g < n:
        y[g:] *= np.exp(-np.arange(n - g) / (0.012 * SR))
    y = body(y, [(90, 2.0), (900, 2.0), (2200, 2.5)], 1.4)
    return edge(np.tanh(1.3 * norm(y, 1.0)) * vel, 0.0005, 0.008)


# ------------------------------------------------------------------ rooms
def room(x, kind):
    """The rooms: 'cave' (the Combalou: long, dark, a slap off the far rock), 'cellar' (small, damp),
    'hall' (the village square), 'plate' (bright, short: the disco)"""
    if kind == 'cave':
        w = gb.reverb(x, 4.8, 0.045, 3200, seed=21)
        k = int(0.19 * SR)
        mono = x if np.ndim(x) == 1 else x.mean(0)
        slap = np.zeros((2, len(mono)))
        slap[0, k:] = studio.lp(mono, 2500)[:-k] * 0.3
        slap[1, int(k * 1.3):] = studio.lp(mono, 2500)[:-int(k * 1.3)] * 0.25
        return w + slap
    if kind == 'cellar':
        return gb.reverb(x, 0.9, 0.012, 5000, seed=22)
    if kind == 'hall':
        return gb.reverb(x, 2.2, 0.03, 6000, seed=23)
    return gb.reverb(x, 1.4, 0.01, 9000, seed=24)

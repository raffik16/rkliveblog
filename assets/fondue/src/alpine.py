"""The Alpine sounds of Life Is a Fondue, built in code: a Swiss cow's bell, an alphorn, and the fondue sounds
ElevenLabs made (vocals/sfx_*.mp3) cut into instruments: the pot's bubbling as a bed, the forks' clinks as a
percussion part."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'never-looked-better', 'src', 'lib'))
import numpy as np  # noqa: E402
import gb  # noqa: E402
import studio  # noqa: E402
import vt  # noqa: E402

SR = gb.SR
SFX = os.path.join(HERE, '..', 'vocals')


def cowbell(f=540.0, decay=0.8, vel=1.0, seed=0):
    """A Swiss cow's bell (a Treichel): a handful of inharmonic partials ringing out, a clank on the strike"""
    rng = np.random.default_rng(seed)
    n = int(decay * 3.0 * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for r, a, d in ((1.0, 1.0, 1.0), (1.52, 0.75, 0.8), (2.16, 0.55, 0.6), (2.71, 0.42, 0.45), (3.42, 0.26, 0.33),
                    (4.18, 0.18, 0.25)):
        fr = f * r * (1 + rng.normal(0, 0.004))
        y += a * np.sin(2 * np.pi * fr * t + rng.random() * 6.28) * np.exp(-t / (decay * d))
    clank = studio.bp(rng.standard_normal(n), 3300, 1.3) * np.exp(-t / 0.01) * 0.8
    y = (y + clank) * np.minimum(1.0, t / 0.0012)
    y *= np.minimum(1.0, (n - np.arange(n)) / (0.25 * SR))        # the ring dies away to nothing, no cut-off
    return gb.norm(y, 0.9 * vel)


def alphorn(m, dur, bright=0.7, scoop=0.45):
    """A long wooden horn: a slow swell, a scoop up into the note, a warm few harmonics, breath and a late
    vibrato"""
    n = int((dur + 0.35) * SR)
    t = gb.t_(n)
    y = gb.voice('saw', m, dur + 0.35, 2, 0.002, glide_from=m - scoop, glide=0.09)[:n]
    vib = 1 + 0.004 * np.sin(2 * np.pi * 4.8 * t) * np.clip((t - 0.6) / 0.6, 0, 1)
    y = y * vib
    cut = 260 + (1500 * bright - 260) * (1 - np.exp(-t / 0.35))
    y = gb.svf(y, cut, 0.18)
    breath = studio.bp(np.random.default_rng(int(m)).standard_normal(n), 900, 0.7) * 0.05
    y = studio.eq(y + breath, ('peak', 520, 1.2, 3.0), ('hp', 60))
    e = np.minimum(t / 0.22, 1) ** 1.5
    g = int(dur * SR)
    e[g:] *= np.exp(-np.arange(n - g) / (0.12 * SR))
    return gb.norm(gb.sat(y * e, 1.2), 0.9)


def sfx(name):
    """One of the fondue sounds, stereo, as ElevenLabs made it"""
    return vt.read(os.path.join(SFX, f'sfx_{name}.mp3'), SR, 2)


def bed(name, seconds, fade=0.06):
    """A looping sound (the bubbling pot) laid end to end for `seconds`, each join crossfaded"""
    x = sfx(name)
    L, f = x.shape[1], int(fade * SR)
    n = int(seconds * SR)
    out = np.zeros((2, n + L))
    ramp = np.linspace(0, 1, f)
    i = 0
    while i < n:
        seg = x.copy()
        seg[:, :f] *= ramp
        seg[:, -f:] *= ramp[::-1]
        out[:, i:i + L] += seg
        i += L - f
    out = out[:, :n]
    r = int(0.3 * SR)
    out[:, -r:] *= np.linspace(1, 0, r)
    return out


def hits(name, top_db=-30.0, length=0.45, hp=0.0):
    """The separate hits in a sound (the forks' clinks): each from its onset, `length` seconds, faded"""
    x = sfx(name)
    m = x.mean(0)
    w = int(0.01 * SR)
    k = len(m) // w
    e = 20 * np.log10(np.sqrt(np.mean(m[:k * w].reshape(k, w) ** 2, 1)) + 1e-9)
    on = [i for i in range(2, k) if e[i] - max(e[max(0, i - 4):i]) > 8 and e[i] > e.max() + top_db]
    out, last = [], -100
    for i in on:
        if i - last < 15:
            continue
        a = max(0, i * w - int(0.004 * SR))
        y = x[:, a:a + int(length * SR)].copy()
        if hp:
            y = np.stack([studio.hp(c, hp) for c in y])
        r = int(0.08 * SR)
        y[:, -r:] *= np.linspace(1, 0, r)
        out.append(gb.norm(y, 0.9))
        last = i
    return out

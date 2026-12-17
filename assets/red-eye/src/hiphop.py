"""Red Eye's hip-hop instruments and vocal tools, on top of Never Looked Better's engine (lib/ and songs.Full).

Everything here is synthesized: no samples. The vocals come from ../vocals, indexed by cut.py.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NLB = os.path.join(HERE, '..', '..', 'never-looked-better', 'src')
sys.path.insert(0, NLB)
sys.path.insert(0, os.path.join(NLB, 'lib'))
import numpy as np  # noqa: E402
import gb  # noqa: E402
import studio  # noqa: E402
import vox  # noqa: E402
import vt  # noqa: E402
from songs import Full  # noqa: E402
from demos import onset  # noqa: E402

SR, N = gb.SR, gb.note
VOCALS = os.path.join(HERE, '..', 'vocals')
WORD = re.compile(r"[^\W_]+(?:['\-]+[^\W_]+)*['\-]?")        # as cut.py: letters (accented too), digits, ' and -


# ------------------------------------------------------------------ the takes
class Takes:
    """Lines from vocals/index.json, cut from their files on demand"""

    def __init__(self, vdir=VOCALS):
        self.dir = vdir
        self.ix = {e['id']: e for e in json.load(open(os.path.join(vdir, 'index.json')))}
        self.audio = {}

    def _wav(self, f):
        if f not in self.audio:
            self.audio[f] = vt.read(os.path.join(self.dir, f))
        return self.audio[f]

    def clip(self, id_, pre=0.03, post=0.12):
        e = self.ix[id_]
        return vox.cut(self._wav(e['file']), max(0, e['t0'] - pre), e['t1'] + post, 0.004, 0.03)

    def sentences(self, id_):
        """[(text, t0, t1)] for a paragraph of Her's, from its word times"""
        e = self.ix[id_]
        out, k = [], 0
        for s in re.split(r'(?<=[.!?])\s+(?=[A-Z\'"])', e['text']):
            n = len(WORD.findall(s))
            if not n:
                continue
            ws = e['words'][k:k + n]
            k += n
            out.append((s, ws[0]['t0'], ws[-1]['t1']))
        return out

    def sentence(self, id_, i, pre=0.04, post=0.18):
        e = self.ix[id_]
        _, t0, t1 = self.sentences(id_)[i]
        return vox.cut(self._wav(e['file']), max(0, t0 - pre), t1 + post, 0.004, 0.04)

    def word(self, id_, i, pre=0.02, post=0.06):
        e = self.ix[id_]
        w = e['words'][i]
        return vox.cut(self._wav(e['file']), max(0, w['t0'] - pre), w['t1'] + post, 0.003, 0.015)

    def crew(self, line, who=('crew_a', 'crew_b'), previews=(0, 1, 2)):
        """Every take of one shout, e.g. 'wheels_up': the designs' previews and the saved crew voices' deliveries"""
        out = []
        for w in who:
            for k in previews:
                id_ = f'design_{w}_{k}.{line}'
                if id_ in self.ix:
                    out.append(self.clip(id_, 0.02, 0.1))
            for id_ in sorted(i for i in self.ix if re.match(rf'^{w}_x\d*\.{line}\.\d+$', i)):
                out.append(self.clip(id_, 0.02, 0.1))
        return out


# ------------------------------------------------------------------ vocal processing
def hype(x):
    """A shout: tight low cut, forward presence, squeezed hard, a little grit"""
    y = vox.chain(x, air=2.0, presence=3.5, comp=8, drive=2.0, hp=160)
    return gb.sat(y, 1.6)


def stack(clips, octave=0.32, spread=0.75, gain=1.0):
    """Gang shout: every take processed, onsets lined up, fanned across the stereo field, with an octave-down
    copy of the first underneath for weight. Returns ((2, n) audio, lead in seconds) for Song.vocal."""
    procs = [hype(c) for c in clips]
    leads = [onset(p) for p in procs]
    P = int(max(leads) * SR)
    L = max(len(p) - int(l * SR) for p, l in zip(procs, leads)) + P
    out = np.zeros((2, L))
    order = sorted(range(len(procs)), key=lambda i: (i % 2, i))
    pans = np.linspace(-spread, spread, len(procs)) if len(procs) > 1 else [0.0]
    for pan, i in zip(pans, order):
        p, s0 = procs[i], P - int(leads[i] * SR)
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        out[0, s0:s0 + len(p)] += p * l
        out[1, s0:s0 + len(p)] += p * r
    if octave:
        o = vox.shift(procs[0], -12)
        s0 = P - int(leads[0] * SR)
        out[:, s0:s0 + len(o)] += octave * o
    out = np.tanh(1.3 * out / (np.abs(out).max() + 1e-9)) / np.tanh(1.3) * gain
    return out, max(leads)


def sung(x, key, scale, amount=0.75):
    """A sung take pulled toward the key: enough to sit with the chords, not the robot setting"""
    return vox.autotune(x, key, scale, amount)


def chipmunk(x, semis=5):
    """Sped-up-soul sound: pitched up without keeping the formants, then filtered like an old record"""
    y = vox.shift(x, semis, 'shifted')
    y = studio.eq(y, ('hp', 260), ('lp', 6500), ('peak', 1400, 0.8, 2.5))
    return gb.sat(y, 1.3)


def fit(x, seconds):
    """Time-stretch a phrase to a length, pitch kept"""
    return vox.stretch(x, seconds / (len(x) / SR)) if len(x) else x


# ------------------------------------------------------------------ talkbox: her voice shaping a synth
def vocoder(mod, carrier, bands=28, lo=90.0, hi=8000.0, frame=1024, hop=256, sib=0.18):
    """Channel vocoder in the STFT domain: the carrier's spectrum takes the modulator's band envelope"""
    n = max(len(mod), len(carrier))
    mod = np.pad(mod, (0, n - len(mod)))
    carrier = np.pad(carrier, (0, n - len(carrier)))
    w = np.hanning(frame)
    starts = range(0, n - frame, hop)
    edges = np.geomspace(lo, hi, bands + 1)
    freqs = np.fft.rfftfreq(frame, 1 / SR)
    band_of = np.clip(np.searchsorted(edges, freqs) - 1, -1, bands - 1)
    out = np.zeros(n + frame)
    norm = np.zeros(n + frame)
    for s in starts:
        M = np.fft.rfft(mod[s:s + frame] * w)
        C = np.fft.rfft(carrier[s:s + frame] * w)
        g = np.zeros_like(freqs)
        for b in range(bands):
            sel = band_of == b
            if not sel.any():
                continue
            em = np.sqrt(np.mean(np.abs(M[sel]) ** 2))
            ec = np.sqrt(np.mean(np.abs(C[sel]) ** 2)) + 1e-9
            g[sel] = em / ec
        out[s:s + frame] += np.fft.irfft(C * g, frame) * w
        norm[s:s + frame] += w ** 2
    y = out[:n] / np.maximum(norm[:n], 1e-3)
    y += sib * studio.hp(mod, 5000, 4)          # the consonants, so the words stay readable
    return gb.norm(y, 0.9)


def carrier_for(words, midis, beat_s, glide=0.07, length=None):
    """A saw that plays one note per word, gliding between them, lined up to the words' times"""
    n = int((length or words[-1]['t1'] + 0.5) * SR)
    notes = []
    for j, (w, m) in enumerate(zip(words, midis)):
        b0 = w['t0'] / beat_s
        b1 = (words[j + 1]['t0'] if j + 1 < len(words) else w['t1'] + 0.4) / beat_s
        notes.append((b0, m, b1 - b0))
    for j in range(1, len(notes)):                    # make the notes touch, so the line glides
        b, m, d = notes[j - 1]
        notes[j - 1] = (b, m, notes[j][0] - b)
    y = studio.glide_line(notes, beat_s, n, glide=glide, vib=0.1, vib_hz=5.0, voices=((0, 0, 0.0), (0, 6, 0.0)),
                          cutoff=7500, drive=1.2).mean(0)
    return y + 0.35 * gb.noise(n) * 0.02


def talkbox(takes, id_, midis, beat_s):
    """A spoken line of hers, sung by a synth through the vocoder"""
    e = takes.ix[id_]
    x = takes.clip(id_, 0.03, 0.2)
    base = e['t0'] - 0.03
    words = [dict(w=w['w'], t0=w['t0'] - base, t1=w['t1'] - base) for w in e['words']]
    c = carrier_for(words, midis, beat_s, length=len(x) / SR)
    y = vocoder(x, c)
    return studio.eq(y, ('hp', 180), ('peak', 1100, 0.9, 3.0), ('lp', 7000))


# ------------------------------------------------------------------ keys, strings, horns
def piano(m, dur, vel=0.8, bright=1.0):
    """A struck string: slightly stretched partials that die faster the higher they are, a felt hammer"""
    n = int((dur + 0.6) * SR)
    t = gb.t_(n)
    f = gb.hz(m)
    y = np.zeros(n)
    for k in range(1, 16):
        fk = k * f * np.sqrt(1 + 0.00035 * k * k)
        if fk > 16000:
            break
        amp = k ** -1.05 * np.exp(-(k - 1) * (1.15 - vel * bright) * 0.22)
        tau = 3.0 / (1 + 0.32 * (k - 1)) * (60 / max(m, 40)) ** 0.6
        y += amp * np.sin(2 * np.pi * fk * t + k) * np.exp(-t / tau)
    y *= 0.55 * np.exp(-t / 0.22) + 0.45
    ham = studio.bp(gb.noise(n), 2600, 1.2) * np.exp(-t / 0.006) * 0.25 * vel
    y = (y + ham) * np.minimum(t / 0.0015, 1)
    g = int(dur * SR)
    if g < n:                                          # the damper comes down at the end of the note
        y[g:] *= np.exp(-np.arange(n - g) / (0.09 * SR))
    return gb.norm(y, 0.8 * vel)


def octaves(m, dur, vel=0.8):
    """The late-90s West Coast move: one note doubled an octave up"""
    a, b = piano(m, dur, vel), piano(m + 12, dur, vel * 0.8)
    L = max(len(a), len(b))
    return np.pad(a, (0, L - len(a))) + np.pad(b, (0, L - len(b)))


def strings(notes, dur, attack=0.35, release=0.6, cutoff=3200, gain=1.0):
    n = int((dur + release) * SR)
    y = sum(gb.voice('saw', m, dur + release, 5, 0.006)[:n] for m in notes) / len(notes)
    t = gb.t_(n)
    y = gb.svf(y, cutoff, 0.15)
    e = np.minimum(t / attack, 1)
    g = int(dur * SR)
    e[g:] *= np.exp(-np.arange(n - g) / (release / 3 * SR))
    y = studio.eq(y * e, ('hp', 180), ('peak', 350, 1.0, -3.0))
    return gb.widen(gb.norm(y, 0.8 * gain), 15, 0.8)


def brass(m, dur, bright=1.0):
    """One horn: a little scoop up into the note, the filter opening with the breath, a brassy formant"""
    n = int((dur + 0.12) * SR)
    t = gb.t_(n)
    y = gb.voice('saw', m, dur + 0.12, 2, 0.004, glide_from=m - 0.5, glide=0.035)[:n]
    cut = 450 + (2600 * bright - 450) * (1 - np.exp(-t / 0.05))
    cut *= 1 - 0.25 * (1 - np.exp(-t / 0.4))
    y = gb.svf(y, cut, 0.22)
    y = studio.eq(y, ('peak', 1100, 1.0, 4.0), ('peak', 2500, 1.4, 2.0), ('hp', 120))
    e = np.minimum(t / 0.014, 1)
    g = int(dur * SR)
    e[g:] *= np.exp(-np.arange(n - g) / (0.03 * SR))
    return gb.sat(y * e, 1.4)


def horns(notes, dur, bright=1.0):
    """A section: trumpets on top, a sax in the middle, a trombone underneath; stereo"""
    top, mid, low = max(notes), sorted(notes)[len(notes) // 2], min(notes)
    parts = [(brass(top + 12, dur, bright * 1.15), -0.3), (brass(top, dur, bright), 0.3),
             (brass(mid, dur, bright * 0.8), 0.0), (brass(low - 12, dur, bright * 0.6), 0.0)]
    n = max(len(p) for p, _ in parts)
    out = np.zeros((2, n))
    for p, pan in parts:
        out[0, :len(p)] += p * np.cos((pan + 1) * np.pi / 4)
        out[1, :len(p)] += p * np.sin((pan + 1) * np.pi / 4)
    return out / len(parts) * 1.6


def rhodes(notes, dur, bright=0.9):
    y = sum(gb.fm_keys(m, dur + 0.3, bright, 0.18) for m in notes) / len(notes)
    t = gb.t_(len(y))
    trem = 1 + 0.12 * np.sin(2 * np.pi * 4.8 * t)              # the suitcase tremolo
    y = y * trem
    r = int(0.25 * SR)
    y[-r:] *= np.linspace(1, 0, r)
    return gb.widen(y, 9, 0.6)


# ------------------------------------------------------------------ drums, by lane
def kit(style):
    """The drum sounds for one lane. Returns dict(kick, snare, clap, hat, ohat, rim, shaker)."""
    if style == 'gfunk':
        return dict(kick=studio.kick(52, decay=0.34, click=0.25, knock=0.35, drive=1.6),
                    snare=studio.snare(210, 0.06, 0.13, 1500, 10000, crack=0.45, mix=0.55),
                    clap=studio.clap(4, tail=0.2, f=1200), hat=studio.hat(0.035, tone=0.45),
                    ohat=studio.hat(0.2, True), rim=studio.rim(), shaker=studio.shaker(0.03))
    if style == 'hard':        # late-90s West Coast: dry, cracking snare, deep kick, crisp hats
        return dict(kick=studio.kick(48, decay=0.42, click=0.35, knock=0.45, drive=1.9),
                    snare=studio.snare(235, 0.05, 0.11, 1900, 13000, crack=0.85, mix=0.62, drive=1.9),
                    clap=studio.clap(3, tail=0.12, f=1500), hat=studio.hat(0.03, tone=0.7),
                    ohat=studio.hat(0.16, True), rim=studio.rim(1900), shaker=studio.shaker(0.025))
    if style == 'boombap':     # dusty: a knocking kick, a fat snare
        return dict(kick=gb.sat(studio.kick(55, decay=0.26, click=0.3, knock=0.65, drive=2.2), 1.4),
                    snare=studio.snare(190, 0.08, 0.17, 1000, 8000, crack=0.55, mix=0.55, drive=1.8),
                    clap=studio.clap(4, tail=0.15, f=1000), hat=studio.hat(0.05, tone=0.4, f_bp=8000),
                    ohat=studio.hat(0.22, True, tone=0.4), rim=studio.rim(1500), shaker=studio.shaker(0.04))
    if style == 'stadium':
        return dict(kick=studio.kick(47, decay=0.5, click=0.3, knock=0.5, drive=2.0),
                    snare=studio.snare(200, 0.07, 0.2, 1300, 11000, crack=0.7, mix=0.6, drive=1.7),
                    clap=studio.clap(5, tail=0.26, f=1100, body=0.3), hat=studio.hat(0.035, tone=0.55),
                    ohat=studio.hat(0.25, True), rim=studio.rim(), shaker=studio.shaker(0.03))
    if style == 'soft':
        return dict(kick=studio.kick(54, decay=0.3, click=0.12, knock=0.25, drive=1.3),
                    snare=studio.snare(220, 0.05, 0.12, 2200, 9000, crack=0.3, mix=0.4, drive=1.2),
                    clap=studio.clap(3, tail=0.18, f=1300), hat=studio.hat(0.03, tone=0.35),
                    ohat=studio.hat(0.18, True, tone=0.35), rim=studio.rim(1600, 0.015), shaker=studio.shaker(0.035))
    raise ValueError(style)


# ------------------------------------------------------------------ the cabin
def chime():
    """The seatbelt chime: two soft bell tones, high then low"""
    def bell(f, n):
        t = gb.t_(n)
        return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d)
                   for r, a, d in ((1, 1.0, 1.1), (2.0, 0.25, 0.5), (3.01, 0.12, 0.25), (4.2, 0.05, 0.12)))
    n = int(2.2 * SR)
    y = np.zeros(n)
    y[:n] += bell(659.3, n)
    k = int(0.55 * SR)
    y[k:] += bell(523.3, n - k)
    return gb.norm(y * np.minimum(gb.t_(n) / 0.004, 1), 0.7)


def cabin(seconds):
    n = int(seconds * SR)
    y = studio.lp(gb.noise(n), 380, 2) * 0.6 + studio.lp(gb.noise(n), 90, 2) * 1.5
    y += 0.08 * np.sin(2 * np.pi * 116 * gb.t_(n))
    return gb.norm(y, 0.5)


def alarm(beats, beat_s):
    """A two-tone warning, one tone per eighth"""
    n = int(beats * beat_s * SR)
    t = gb.t_(n)
    step = (t / (beat_s / 2)).astype(int)
    f = np.where(step % 2 == 0, 880.0, 698.5)
    y = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR))
    gate = ((t % (beat_s / 2)) < beat_s * 0.36).astype(float)
    return studio.eq(y * gate * 0.4, ('lp', 2600), ('hp', 400))


# ------------------------------------------------------------------ DJ moves
def scratch(x, beats, beat_s, strokes=((0, 0.0), (0.25, 0.55), (0.5, 0.05), (0.75, 0.6), (1.0, 0.0))):
    """Move a record back and forth under the needle: strokes = (beat, position as a share of the clip)"""
    n = int(beats * beat_s * SR)
    kt = np.array([s[0] for s in strokes]) * beat_s * SR
    kp = np.array([s[1] for s in strokes]) * len(x)
    i = np.arange(n)
    pos = np.interp(i, kt, kp)
    pos = np.convolve(pos, np.ones(220) / 220, 'same')       # a hand, not a ruler
    y = np.interp(pos, np.arange(len(x)), x)
    return studio.eq(y, ('hp', 200), ('peak', 2000, 1.0, 3.0))


class Teaser(Full):
    """A song with tape stops (every bus but the vocals slows to a halt over a stretch)"""

    def __init__(self, bpm, bars, swing=0.0):
        super().__init__(bpm, bars, swing)
        self.stops = []
        self.jit = 0.8            # dB of variation on every drum hit but the kick: played, not pasted

    def tape_stop(self, beat, beats):
        self.stops.append((beat, beats))

    def finish(self, studio_cfg=None, **mix):
        for b0, nb in self.stops:
            i0, i1 = int(self.time(b0) * SR), int(self.time(b0 + nb) * SR)
            L = i1 - i0
            u = np.arange(L) / L
            pos = i0 + np.cumsum((1 - u) ** 1.6)                  # the platter slowing down
            for name, x in self.buses.items():
                if name in ('vox', 'vrev', 'vdly'):
                    continue
                for c in range(2):
                    seg = np.interp(pos, np.arange(len(x[c])), x[c])
                    x[c, i0:i1] = seg * (1 - u ** 3)
        return super().finish(studio_cfg, **mix)


def choir(notes, dur, vowel='ah', attack=0.45, release=0.9):
    """A synth choir: a saw ensemble through the formants of a sung vowel, swelling in slowly"""
    F = {'ah': ((800, 80, 1.0), (1150, 90, 0.55), (2900, 120, 0.25), (3900, 130, 0.12)),
         'oh': ((450, 70, 1.0), (800, 80, 0.5), (2830, 100, 0.15), (3800, 120, 0.08))}[vowel]
    n = int((dur + release) * SR)
    src = sum(gb.voice('saw', m, dur + release, 4, 0.005)[:n] for m in notes) / len(notes)
    y = sum(g * studio.bp(src, f, f / bw) for f, bw, g in F)
    t = gb.t_(n)
    e = np.minimum(t / attack, 1)
    g_ = int(dur * SR)
    e[g_:] *= np.exp(-np.arange(n - g_) / (release / 3 * SR))
    return gb.widen(gb.norm(y * e, 0.7), 18, 0.9)


# ------------------------------------------------------------------ a real crowd, not a robot
def _man(x):
    """A man's voice from a woman's take: the pitch down 8 semitones, the formants down 4 (a longer throat)"""
    return vox.shift(vox.shift(x, -4, 'shifted'), -4, 'preserved')


def crowd(clips, n=24, seed=0, late=0.035, men=0.4, far=0.6, width=0.95, room=0.45):
    """Fans shouting a line together. Every voice is its own person: its own pitch, a man or a woman, its own
    distance (further is quieter and duller), its own side, and its own timing: people are late, never early,
    and never together. Light processing, so it sounds like people, not a gang-vocal plug-in. Then the room:
    a short slap off the stands and a big hall. Returns ((2, n) audio, lead in seconds) for Song.vocal."""
    rng = np.random.default_rng(seed)
    base = [vox.chain(c, air=1.0, presence=1.0, comp=3, drive=1.0, hp=150) for c in clips]
    leads = [onset(b) for b in base]
    P = int((max(leads) + 0.02) * SR)
    L = max(len(b) - int(l * SR) for b, l in zip(base, leads)) + P + int(0.4 * SR)
    dry = np.zeros((2, L))
    for i in range(n):
        j = i % len(base)
        if rng.random() < men:
            y = _man(vox.shift(base[j], rng.uniform(-1.5, 1.5), 'shifted'))
        else:
            y = vox.shift(base[j], rng.uniform(-2.0, 2.0), 'shifted' if rng.random() < 0.5 else 'preserved')
        d = rng.random() * far
        y = studio.lp(y, 9500 - 6000 * d) * 10 ** (-d * 10 / 20) * rng.uniform(0.7, 1.0)
        s0 = P - int(leads[j] * SR) + int(abs(rng.normal(0, late)) * SR)
        pan = rng.uniform(-width, width)
        y = y[:L - s0]
        dry[0, s0:s0 + len(y)] += y * np.cos((pan + 1) * np.pi / 4)
        dry[1, s0:s0 + len(y)] += y * np.sin((pan + 1) * np.pi / 4)
    mono = dry.mean(0)
    slap = np.zeros_like(dry)
    k = int(0.11 * SR)
    slap[:, k:] = studio.lp(mono, 3500)[:-k] * 0.22
    hall = gb.reverb(mono, 2.4, pre=0.03, bright=5500)
    out = dry + slap + room * hall
    return out / (np.abs(out).max() + 1e-9) * 0.9, P / SR


def roar(seconds, seed=0, whoas=()):
    """The cheer after a chant: a swell of noise shaped like a crowd (the band where voices live, wobbling as
    people come and go) with a few real WHOAs stretched out on top. Mono."""
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = gb.t_(n)
    x = studio.bp(gb.noise(n), 900, 0.6) + 0.5 * studio.bp(gb.noise(n), 2400, 0.9)
    wob = 1 + 0.35 * np.interp(t, np.linspace(0, seconds, 40), rng.uniform(-1, 1, 40))
    env = np.minimum(t / 0.25, 1) * np.exp(-np.maximum(t - 0.4, 0) / (seconds * 0.35))
    y = gb.norm(x * wob * env, 0.25)
    for w in whoas:
        for k in range(3):
            z = vox.stretch(w, rng.uniform(1.8, 2.6))
            z = vox.shift(z, rng.uniform(-3, 2), 'shifted') if rng.random() < 0.6 else _man(z)
            z = studio.lp(z, 5000) * rng.uniform(0.25, 0.45)
            at = int(rng.uniform(0.0, 0.25) * SR)
            z = z[:n - at]
            y[at:at + len(z)] += z * np.linspace(1, 0.2, len(z))
    return gb.norm(y, 0.7)


# ------------------------------------------------------------------ reggaeton percussion
def timbale(f=620, decay=0.22):
    """A timbale: a bright metal shell rung by a stick; the rim-shot crack and the ringing overtones"""
    n = int((decay + 0.05) * SR)
    t = gb.t_(n)
    shell = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (decay * d)) for r, a, d in
                ((1.0, 1.0, 1.0), (1.47, 0.6, 0.7), (2.09, 0.45, 0.5), (2.76, 0.3, 0.35), (3.4, 0.2, 0.25)))
    stick = studio.hp(gb.noise(n), 2500) * np.exp(-t / 0.006)
    y = shell * (1 - np.exp(-t / 0.0006)) + 1.2 * stick
    return gb.norm(studio.hp(y, 250), 0.8)


def guiro(seconds=0.16, ridges=48.0):
    """A guiro scrape: noise through the ridges of a gourd (an amplitude buzz) in the band of hollow wood"""
    n = int(seconds * SR)
    t = gb.t_(n)
    buzz = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * ridges * t * (1 + 0.15 * t / seconds)))
    y = studio.bp(gb.noise(n), 3200, 1.4) * buzz
    env = np.minimum(t / 0.01, 1) * np.minimum((seconds - t) / 0.02, 1)
    return gb.norm(y * env, 0.6)

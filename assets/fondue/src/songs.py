"""Life Is a Fondue: a Queso Shower single.

usage: python3 -I songs.py <out dir>        writes "<out>/Life Is a Fondue.wav" and "Life Is a Fondue.cues.json"

Life is a fondue: keep the fire low, everybody in the same pot, nobody eats alone, drop your bread and you
pay, and the best part (the crust at the bottom, la religieuse) only goes to the ones who stay. Red Eye's fire
at 98 BPM (the stadium kit, the sliding 808, timpani, horns, strings and choir) with an Alpine twist (a cow's
bell, an alphorn, a Swiss accordion, a yodel) and real fondue sounds from ElevenLabs in the beat: the match and
the burner, the pot bubbling, forks clinking, a cheese pull, the bread dropping in, the crust scraped off the
bottom, friends laughing and a toast.

  bar 0       the match, the flame, her tag            bars 25-32  hook 2: the choir under it
  bars 1-4    the recipe over the pot, the yodel       bars 33-40  the bridge: drums out, the story, the crust
  bars 5-12   hook 1: the drop                         bars 41-48  the last hook, up a tone
  bars 13-20  the verse                                bars 49-52  at the table: laughs, a toast, santé
  bars 21-24  build 2: somebody dropped their bread

The chords are F minor, D flat, A flat, E flat, one a bar from bar 1 (G minor, E flat, B flat, F from bar 41).
"""
import copy
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'red-eye', 'src'))
import hiphop as h  # noqa: E402  (puts Never Looked Better's lib on the path)
from hiphop import N, SR, gb, studio, vox, vt, onset  # noqa: E402
import teasers as tz  # noqa: E402  (Red Eye's helpers and takes: the producer tag)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'cultured', 'src'))
import band  # noqa: E402  (Cultured's instruments: the accordion)
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import alpine  # noqa: E402
import melodies  # noqa: E402
from voices import Takes  # noqa: E402

T = Takes()
BPM, BARS = 98, 53
TITLE = 'Life Is a Fondue'
_active_db = studio.active_db


def _active_db_safe(x, floor=-45):
    """studio.active_db, except a bus quieter than its floor (a faint delay send) is measured against its own
    loudest moments instead of reading as silence, which would have it turned up by 100 dB"""
    v = _active_db(x, floor)
    if v <= -119.0 and np.abs(x).max() > 0:
        return _active_db(x, -200)
    return v


studio.active_db = _active_db_safe

PROG = [('F1', ['F4', 'Ab4', 'C5']), ('Db2', ['F4', 'Ab4', 'Db5']), ('Ab1', ['Eb4', 'Ab4', 'C5']), ('Eb2', ['Eb4', 'G4', 'Bb4'])]
PROG_UP = [('G1', ['G4', 'Bb4', 'D5']), ('Eb2', ['G4', 'Bb4', 'Eb5']), ('Bb1', ['F4', 'Bb4', 'D5']), ('F2', ['F4', 'A4', 'C5'])]
UP = 41                                                   # the bar the last hook goes up a tone
MAP = [('Tag', 0), ('Intro', 1), ('Hook', 5), ('Verse', 13), ('Build 2', 21), ('Hook 2', 25), ('Bridge', 33),
       ('Hook 3 (up a tone)', 41), ('At the table', 49)]
HOOK = [0, 1, 2, 3, 0, 4, 5, 6]                           # the sung line each hook bar uses (bar 5 is bar 1 again)
ANSWER = {0: 0, 1: 1, 2: 2, 4: 0, 5: 3, 7: 4}             # hook bar -> the crowd's answer on its last beat


def B(bar, beat=0.0):
    return bar * 4 + beat


# ================================================================== the song and its timeline
def song():
    s = h.Teaser(BPM, BARS, 0.05)
    s.bpb = 4
    s.cues = []
    return s


def cue(s, beat, kind, **kw):
    s.cues.append(dict(t=round(float(s.time(beat)), 3), kind=kind, **kw))


def rap_chain(y):
    return vox.chain(y, air=2.5, presence=2.0, comp=4, drive=1.3, hp=100)


def pop_chain(y):
    return vox.chain(y, air=3.0, presence=2.5, comp=4, drive=1.3, hp=110)


def soft_chain(y):
    return vox.chain(y, air=1.5, presence=1.5, comp=3, drive=1.1, hp=90)


def tightened(id_, cap, pre=0.03, post=0.15, xf=0.008):
    """A said line from its take, every pause between words cut to at most `cap` seconds (rappers don't wait
    at commas), and where each word lands in the result: (audio, [(start, end)] per word)"""
    e = T.ix[id_]
    x = T.wav(e['file'])
    words = T.aligned_words(id_)
    segs, cur = [], max(0.0, words[0][1] - pre)
    for (_, _, t1), nxt in zip(words, words[1:]):
        if nxt[1] - t1 > cap:
            segs.append((cur, t1 + cap / 2))
            cur = nxt[1] - cap / 2
    segs.append((cur, words[-1][2] + post))
    f = int(xf * SR)
    out, starts, pos = np.zeros(0), [], 0
    for a, b in segs:
        piece = x[int(a * SR):int(b * SR) + f].copy()
        if len(out):
            ramp = np.linspace(0, 1, f)
            out[-f:] = out[-f:] * (1 - ramp) + piece[:f] * ramp
            piece = piece[f:]
            starts.append(pos - f)
        else:
            starts.append(0)
        out = np.concatenate([out, piece])
        pos = len(out)

    def where(t):
        for (a, b), st in zip(segs, starts):
            if t <= b + 1e-6:
                return (st + (max(t, a) - a) * SR) / SR
        return len(out) / SR
    r, a = int(0.03 * SR), int(0.004 * SR)
    out[-r:] *= np.linspace(1, 0, r)
    out[:a] *= np.linspace(0, 1, a)
    return out, [(where(t0), where(t1)) for _, t0, t1 in words]


def display_words(id_, n):
    """A said line's words as the lyric sheet spells them ("Gruyère", not the voice's "Groo-yair")"""
    base, k = id_.rsplit('.', 1)
    shown = T.lines[base]['lyric'][int(k)].split()
    if len(shown) == n:
        return shown
    said = T.ix[id_]['text'].split()
    return said if len(said) == n else (shown + [''] * n)[:n]


def line(s, beat, id_, gain=1.0, verb=0.15, dly=0.0, cap=0.12, chain=rap_chain, pan=0.0):
    """A said line with its first sound on the beat; returns how many beats it lasts from there"""
    y, spans = s._memo(('line', id_, cap), lambda: tightened(id_, cap))
    lead = onset(y)
    s.vocal(beat, (chain(y), lead), gain, pan, verb, dly, bus='vox', processed=True)
    start = float(s.time(beat)) - lead
    shown = display_words(id_, len(spans))
    cue(s, beat, 'line', id=id_, who='her', text=' '.join(shown), dur=round(spans[-1][1] - lead, 2),
        words=[dict(w=w, t=round(start + a, 3), e=round(start + b, 3)) for w, (a, b) in zip(shown, spans)])
    return (spans[-1][1] - lead) / s.beat


def fix(y, lead, notes, beat_s, strength=0.7, shift=0.0):
    """Nudge a sung line onto its notes, keeping some of the singer's own movement (vibrato, scoops)"""
    segs = []
    for n in notes:
        for b, d, m in (n if isinstance(n[0], tuple) else (n,)):
            segs.append((b * beat_s + lead - 0.02, (b + d) * beat_s + lead, m + shift))
    f0, hop = vox.f0_track(y)

    def target(t, fa):
        for a, b, m in segs:
            if a <= t < b:
                got = vt.midi(fa)
                if abs(got - m) > 1.6:              # a stray octave or a scoop: leave it
                    return None
                return float(gb.hz(m + (got - m) * (1 - strength)))
        return None
    return vox.psola(y, target, hop, f0)


def sung_timing(s, beat, id_, k):
    """A sung line's syllables and words in song seconds, from its melody (the singing follows it exactly)"""
    t0 = float(s.time(beat))
    notes = melodies.lines(id_)[k]
    syl = []
    for n in notes:
        nn = n if isinstance(n[0], tuple) else (n,)
        syl.append((t0 + nn[0][0] * s.beat, t0 + (nn[-1][0] + nn[-1][1]) * s.beat))
    sing = T.lines[id_]['sing'][k].split()
    counts = [len([p for p in re.split(r'[/\-]', w) if any(c.isalpha() for c in p)]) for w in sing]
    shown = T.lines[id_]['lyric'][k].split()
    words, i = [], 0
    for w, c in zip(shown if len(shown) == len(sing) else sing, counts):
        words.append(dict(w=w, t=round(syl[i][0], 3), e=round(syl[i + c - 1][1], 3)))
        i += c
    return dict(words=words, syl=[[round(a, 3), round(b, 3)] for a, b in syl])


def sung_line(s, beat, id_, k, gain=1.0, verb=0.18, dly=0.0, strength=0.75, shift=0.0, dbl=0.0, chain=pop_chain):
    """Line k of a sung id on the beat its first note is written on. shift: semitones (the last hook's key)"""
    def make():
        y, lead = T.sung(id_, k)
        y = fix(y, lead, melodies.lines(id_)[k], s.beat, strength) if strength else y
        if shift:
            y = vox.shift(y, shift)
        return chain(y), lead
    y, lead = s._memo(('sung', id_, k, strength, shift), make)
    s.vocal(beat, (y, lead), gain, 0.0, verb, dly, bus='vox', processed=True)
    if dbl:
        d = s._memo(('dbl', id_, k, shift), lambda: vox.double(y))
        s.vocal(beat, (d, lead), dbl, bus='vox', processed=True)
    cue(s, beat, 'sung', id=id_, k=k, who='her', text=T.lines[id_]['lyric'][k],
        dur=round(melodies.length(id_, k) * s.beat, 2), **sung_timing(s, beat, id_, k))


def heard(y, lead, drop_db=20.0):
    """How long a clip is heard: from its first sound until it falls drop_db under its loudest moment"""
    m = y.mean(0) if y.ndim > 1 else y
    w = int(0.01 * SR)
    k = len(m) // w
    e = np.sqrt(np.mean(m[:k * w].reshape(k, w) ** 2, 1))
    on = np.where(e > e.max() * 10 ** (-drop_db / 20))[0]
    return round(max(0.1, (on[-1] + 1) * w / SR - lead), 2)


def gang(s, beat, k, loud=1.0, n=24, seed=0, verb=0.1, cheer=False):
    """The friends at the table shouting gang line k: five voices (two women, three men) spread into a crowd"""
    big = n > 30
    y, lead = s._memo(('gang', k, n, seed), lambda: h.crowd(T.shouts(k), n=n, seed=seed + 7 * k, men=0.0,
                                                          far=0.45 if big else 0.6, room=0.4 if big else 0.3))
    s.vocal(beat, (y, lead), 1.25 * loud, 0.0, verb, 0.0, processed=True)
    if cheer:
        r = s._memo(('roar', seed), lambda: gb.widen(h.roar(2.4, seed), 20, 0.9))
        s.vocal(beat + 1.0, (r, 0.0), 0.4 * loud, 0.0, 0.1, processed=True)
    cue(s, beat, 'gang', text=T.d['gang'][0]['lyric'][k], dur=heard(y, lead))


# ================================================================== the fondue sounds
def prep(name, trim=None, rms=0.1):
    """One of ElevenLabs' fondue sounds, trimmed and faded, its sounding part set to a common loudness"""
    x = alpine.sfx(name)
    if trim:
        x = x[:, int(trim[0] * SR):int(trim[1] * SR)].copy()
        f = int(0.01 * SR)
        x[:, :f] *= np.linspace(0, 1, f)
        x[:, -f * 8:] *= np.linspace(1, 0, f * 8)
    m = x.mean(0)
    w = int(0.02 * SR)
    k = len(m) // w
    e = np.sqrt(np.mean(m[:k * w].reshape(k, w) ** 2, 1))
    act = e[e > e.max() * 0.1]
    return x * (rms / (np.sqrt(np.mean(act ** 2)) + 1e-9))


def foley(s, beat, name, gain=1.0, trim=None, bus='foley'):
    y = s._memo(('sfx', name, trim), lambda: prep(name, trim))
    s.add(bus, beat, y, gain)
    cue(s, beat, 'sfx', name=name)


def pot(s, b0, b1, gain=1.0, fade_in=1.0, fade_out=1.0):
    """The pot bubbling from beat b0 to beat b1, faded in and out over the given beats"""
    secs = (b1 - b0) * s.beat
    y = alpine.bed('bubble', secs)
    y = y * (0.1 / (np.sqrt(np.mean(y ** 2)) + 1e-9))
    n = y.shape[1]
    a, z = int(fade_in * s.beat * SR), int(fade_out * s.beat * SR)
    if a:
        y[:, :a] *= np.linspace(0, 1, a)
    if z:
        y[:, -z:] *= np.linspace(1, 0, z)
    s.add('amb', b0, y, gain)


CLINKS = None


def clinks(s, bar0, bars, steps, gain=0.5):
    """The forks on the pot as a percussion part: one clink per step in 16 ('x'), taking turns"""
    global CLINKS
    if CLINKS is None:
        CLINKS = alpine.hits('forks', hp=700)
    j = 0
    for bar in range(bar0, bar0 + bars):
        for k, c in enumerate(steps):
            if c != '.':
                y = CLINKS[j % len(CLINKS)]
                s.add('tops', B(bar, k / 4), y, gain * (1.0 if c == 'x' else 0.6), pan=0.35 * np.sin(j * 1.7))
                j += 1


# ================================================================== the band
class Fire:
    """Red Eye's fire (Final Approach's production) on this song's chords, one a bar from bar 1"""

    def __init__(self, s):
        self.s = s
        self.k, self.k2 = h.kit('stadium'), h.kit('hard')
        self.timp = studio.tom(85, 0.45)

    @staticmethod
    def at(bar):
        return (PROG_UP if bar >= UP else PROG)[(bar - 1) % 4]

    def chord(self, bar):
        return [N(n) for n in self.at(bar)[1]]

    def root(self, bar):
        return N(self.at(bar)[0])

    def drums(self, bar0, bars, double=False, g=1.0):
        s, k, k2 = self.s, self.k, self.k2
        pat = dict(kick='x.......x.x...x.' if double else 'x.......x.....x.', snare='....x.......x...',
                   hats='xxxxxxxxxxxxxxxx' if double else 'x.x.x.x.x.x.x.x.', clap='....x.......x...', ohat='..x...x...x...x.')
        tz.drums(s, k, bar0, bars, g=g, **pat)
        s.kit(bar0, bars, [(k2['snare'], '....x.......x...', 0.45 * g, 0.15, None), (k2['rim'], '..........x....x', 0.3 * g, -0.25, None)])

    def verse_drums(self, bar0, bars):
        tz.drums(self.s, self.k, bar0, bars, kick='x.........x.....', snare='....x.......x...', hats='x.x.x.x.x.x.x.xx',
                 ohat='......x.........', g=0.85)

    def eightoeight(self, bar0, bars, gain=0.9):
        notes = []
        for bar in range(bar0, bar0 + bars):
            r, b = self.root(bar), bar * 4
            notes += [(b, r, 1.5), (b + 1.5, r, 0.5), (b + 2.5, r, 0.75), (b + 3.25, r + 12, 0.25), (b + 3.5, r, 0.5)]
        self.s.add('sub', 0, studio.sub_line(notes, self.s.beat, self.s.n, drive=2.4, glide=0.06), gain)

    def roll(self, b0, beats, rate=4):
        n = int(beats * rate)
        for j in range(n):
            self.s.add('drums', b0 + j / rate, self.timp, 0.25 + 0.6 * (j / n) ** 1.5, pan=0.1 * np.sin(j))

    def stabs(self, bar0, bars, g=0.5):
        for bar in range(bar0, bar0 + bars):
            for j in (0.5, 2.5, 3.5):
                tz.horn(self.s, B(bar, j), self.chord(bar), 0.22, g, bright=1.2)

    def bed(self, bar0, bars, choir=False, g=0.4):
        s = self.s
        for bar in range(bar0, bar0 + bars):
            notes = [m - 12 for m in self.chord(bar)]
            tz.strings(s, B(bar), notes, 4, g)
            if choir:
                s.add('music', B(bar), s._memo(('choir', tuple(notes)), lambda notes=notes: h.choir(notes, 4 * s.beat)), 0.5)

    def claps(self, b0, b1):
        for b in np.arange(b0, b1, 0.5):
            self.s.add('drums', float(b), self.k['clap'], 0.5, pan=0.3 * np.sin(b))

    def build(self, bar0, gap_shout):
        """The last two bars before a drop: the roll speeding up, a riser, the filter, one beat of nothing"""
        self.s.build(bar0, 2, self.k['snare'], gap=1.0, hp=900, buses=('drums', 'tops', 'sub', 'bass', 'music', 'fx', 'lead', 'bells'))
        gap_shout(B(bar0, 7))


def bells(s, bar0, bars, steps='x.........x.....', gain=0.5, far=False):
    """The cows' bells: a low one on the bar, a high one answering"""
    lo = s._memo(('bell', 430), lambda: alpine.cowbell(430, 0.9, seed=1))
    hi = s._memo(('bell', 655), lambda: alpine.cowbell(655, 0.6, seed=2))
    for bar in range(bar0, bar0 + bars):
        for k, c in enumerate(steps):
            if c != '.':
                y = lo if k < 8 else hi
                s.add('bells', B(bar, k / 4), y, gain * (0.45 if far else 1.0), pan=(-0.6 if k < 8 else 0.6) * (1.4 if far else 0.5))
                if far:
                    s.add('mrev', B(bar, k / 4), y, gain * 0.5)


def horn_call(s, beat, notes, beats=1.0, gain=0.8):
    """The alphorn: long notes, one after another (beats each, or (note, beats) pairs)"""
    for n in notes:
        m, d = (n if isinstance(n, tuple) else (n, beats))
        y = s._memo(('alp', m, d), lambda m=m, d=d: alpine.alphorn(N(m), d * s.beat))
        s.add('lead', beat, y, gain)
        s.add('mrev', beat, y, gain * 0.5)
        beat += d


def squeeze_box(s, bar0, bars, f, g=0.5, sustain=False):
    """The Swiss accordion: offbeat chord stabs in the verse (the polka in it), long swelling chords in the bridge"""
    for bar in range(bar0, bar0 + bars):
        ch = f.chord(bar)
        if sustain:
            y = s._memo(('acc', tuple(ch), 'long'), lambda ch=ch: band.accordion(ch, 4 * s.beat, musette=False, swell=0.6, seed=3))
            s.add('music', B(bar), y, g)
            s.add('mrev', B(bar), y, g * 0.4)
        else:
            y = s._memo(('acc', tuple(ch), 'stab'), lambda ch=ch: band.accordion(ch, 0.24, musette=False, seed=4))
            for j in (1.5, 3.5):
                s.add('music', B(bar, j), y, g, pan=0.15)


# ================================================================== the song
def fondue():
    s = song()
    s.end = s.time(B(52, 3))
    for name, bar in MAP:
        s.section(name, bar)
        cue(s, B(bar), 'section', name=name)
    f = Fire(s)

    # ---- bar 0: the match is struck, the burner catches, the pot starts to bubble; her tag
    foley(s, B(0), 'burner', 1.1)
    tz.tag(s, B(0, 1.75))
    pot(s, B(0, 1.5), B(5, 1), 1.0, fade_in=3.0, fade_out=1.0)

    # ---- bars 1-4: the recipe over the pot; the alphorn, the bells, the forks; "Now stir." and the yodel
    horn_call(s, B(1), [('F3', 8), ('C3', 4), ('Eb3', 4)], gain=0.55)
    bells(s, 1, 4, 'x...............', 0.4, far=True)
    clinks(s, 3, 2, '..x.....x...x...', 0.35)
    at = B(1)
    at += line(s, at, 'f1.in.0', 1.0, 0.2, 0.15, cap=0.2) + 0.5
    at += line(s, max(at, B(1, 3)), 'f1.in.1', 1.0, 0.2, 0.15, cap=0.2) + 0.5
    line(s, max(at, B(2, 3.5)), 'f1.in.2', 1.0, 0.2, 0.15, cap=0.12)
    line(s, B(3, 3.75), 'f1.in.3', 1.05, 0.2, 0.2, cap=0.12)
    sung_line(s, B(4, 1), 'f1.yo', 0, 1.0, 0.3, 0.2, strength=0.0)
    foley(s, B(4, 0.7), 'stretch', 0.8)
    f.roll(B(4), 4)
    s.rev_crash(B(5), 2.0, 0.5)

    def hook(at_bar, big=False, choir=False, shift=0.0):
        for j, k in enumerate(HOOK):
            sung_line(s, B(at_bar + j), 'f1.hook', k, 1.0, 0.18 if not big else 0.22, 0.12, shift=shift, dbl=0.4)
            if j in ANSWER:
                gang(s, B(at_bar + j, 3), ANSWER[j], 1.15 if big else 0.95, n=40 if big else 24, seed=at_bar,
                     cheer=big and j == 7)
        bells(s, at_bar, 8, 'x.........x.....', 0.55)
        clinks(s, at_bar, 8, '..............x.', 0.3)

    # ---- bars 5-12: hook 1, the drop
    tz.drop_hit(s, B(5), f.root(5))
    f.drums(5, 8)
    f.eightoeight(5, 8)
    f.bed(5, 8, g=0.35)
    f.stabs(5, 8, 0.4)
    hook(5)
    tz.fills(s, f.k, (8, 12))
    pot(s, B(5), B(13), 0.35, 0, 0)

    # ---- bars 13-20: the verse, over the pot, the forks and the accordion's offbeats
    f.verse_drums(13, 8)
    f.eightoeight(13, 8, 0.7)
    s.level(B(13), B(21), -2.5, buses=('drums', 'tops', 'sub', 'bass', 'music', 'mrev', 'bells', 'kick'))
    squeeze_box(s, 13, 8, f, 0.45)
    clinks(s, 13, 8, '..x...x.....x...', 0.45)
    bells(s, 13, 8, 'x...............', 0.4)
    pot(s, B(13), B(21), 0.5, 0, 0)
    for j in range(8):
        line(s, B(13 + j), f'f1.v1.{j}', 1.0, 0.12, 0.0 if j % 2 == 0 else 0.15, cap=0.12)
    tz.hat_roll(s, f.k, B(16, 3))

    # ---- bars 21-24: the music stops; plop. Somebody dropped their bread. Then the build into hook 2
    s.tape_stop(B(20, 3), 1.0)
    foley(s, B(21), 'plop', 1.3)
    pot(s, B(20, 3), B(25), 0.9, 0.5, 1.0)
    gang(s, B(21, 1.5), 5, 1.0, n=24, seed=21)
    line(s, B(22), 'f1.b2.0', 1.0, 0.2, 0.15, cap=0.12)
    line(s, B(22, 2.5), 'f1.b2.1', 1.0, 0.15, 0.2, cap=0.12)
    squeeze_box(s, 22, 1, f, 0.4)
    bells(s, 22, 1, 'x.......x.......', 0.45)
    f.drums(23, 2, g=0.8)
    f.eightoeight(23, 2, 0.75)
    f.roll(B(23), 8)
    foley(s, B(24, 0.7), 'stretch', 0.9)
    f.build(23, lambda b: gang(s, b, 6, 1.1, n=24, seed=24))

    # ---- bars 25-32: hook 2, the choir and strings under it
    tz.drop_hit(s, B(25), f.root(25))
    f.drums(25, 8)
    f.eightoeight(25, 8)
    f.bed(25, 8, choir=True, g=0.4)
    f.stabs(25, 8, 0.5)
    hook(25, choir=True)
    tz.fills(s, f.k, (28, 32))

    # ---- bars 33-40: the bridge. Drums out: the pot, the accordion and a piano, bells far off, the story;
    # the laughter, the crust scraped off the bottom, the best part, the match struck again
    squeeze_box(s, 33, 8, f, 0.4, sustain=True)
    s.level(B(33), B(40, 2), -4.0, buses=('music', 'mrev', 'amb', 'lead', 'bells'))
    for bar in range(33, 41):
        tz.pno(s, B(bar), f.chord(bar)[0] - 12, 2, 0.35)
        tz.pno(s, B(bar, 2), f.chord(bar)[1] - 12, 2, 0.25, oct_=False)
    bells(s, 33, 8, 'x.......x.......', 0.35, far=True)
    pot(s, B(33), B(41), 1.0, 2.0, 0.5)
    horn_call(s, B(37), [('Ab3', 4), ('Eb3', 4), ('F3', 4), ('C4', 4)], gain=0.4)
    f.bed(39, 2, choir=True, g=0.3)
    line(s, B(33, 0.5), 'f1.br.0', 1.0, 0.35, 0.2, cap=0.3, chain=soft_chain)
    line(s, B(35), 'f1.br.1', 1.0, 0.35, 0.2, cap=0.3, chain=soft_chain)
    line(s, B(35, 3.5), 'f1.br.2', 1.0, 0.35, 0.2, cap=0.3, chain=soft_chain)
    foley(s, B(36, 1.5), 'table', 0.7, trim=(0.15, 2.4))
    line(s, B(37, 1.5), 'f1.br.3', 1.0, 0.35, 0.2, cap=0.3, chain=soft_chain)
    foley(s, B(39, 0.5), 'scrape', 1.0)
    line(s, B(39, 2.5), 'f1.br.4', 1.0, 0.35, 0.25, cap=0.3, chain=soft_chain)
    line(s, B(40, 0.5), 'f1.br.5', 1.05, 0.35, 0.3, cap=0.3, chain=soft_chain)
    foley(s, B(40, 3), 'burner', 1.0)
    f.roll(B(40), 4)
    s.rev_crash(B(41), 2.0, 0.6)

    # ---- bars 41-48: the last hook, up a tone; everything, the big crowd, claps and double time at the end
    tz.drop_hit(s, B(41), f.root(41))
    f.drums(41, 4)
    f.drums(45, 4, double=True)
    f.eightoeight(41, 8)
    f.bed(41, 8, choir=True, g=0.45)
    f.stabs(41, 8, 0.55)
    hook(41, big=True, shift=2.0)
    f.claps(B(45), B(49))
    tz.hat_roll(s, f.k, B(44, 3))

    # ---- bars 49-52: at the table. The last hit, the friends laughing, a toast, santé; the yodel far away
    b = B(49)
    s.add('kick', b, f.k['kick'], 1.1)
    s.kicks.append(s.time(b))
    s.add('fx', b, s._memo('crash', studio.crash), 0.7)
    s.add('fx', b, s._memo('impact', studio.impact), 0.6)
    tz.horn(s, b, f.chord(49), 3.0, 0.9, bright=1.1)
    s.add('music', b, s._memo(('choir', 'end'), lambda: h.choir([m - 12 for m in f.chord(49)], 4 * s.beat)), 0.6)
    tz.sub(s, b, f.root(49), 3)
    foley(s, B(49, 0.5), 'table', 1.0)
    pot(s, B(49, 1), B(52, 3), 0.8, 2.0, 3.0)
    squeeze_box(s, 50, 2, f, 0.35, sustain=True)
    line(s, B(50, 2), 'f1.out.0', 1.0, 0.25, 0.2, cap=0.2, chain=soft_chain)
    gang(s, B(50, 3), 7, 0.9, n=24, seed=50)
    line(s, B(51, 0.5), 'f1.out.1', 1.1, 0.3, 0.25, cap=0.2, chain=soft_chain)
    sung_line(s, B(51, 3), 'f1.yo', 0, 0.45, 0.7, 0.5, strength=0.0)
    return s, FONDUE, TITLE


FONDUE = dict(levels=dict(kick=-12.0, drums=-16.0, tops=-26.0, sub=-14.5, bass=-18.5, music=-20.5, lead=-19.5,
                          vox=-11.0, fx=-24.0, amb=-22.0, foley=-19.0, bells=-25.0),
              drums_comp=(-22, 4, 4, 70, 0.55),
              dly=dict(beats=0.75, fb=0.3, rel=-17, eq=(('hp', 500), ('lp', 5000))),
              master=dict(lufs=-8.0, clip_db=3.0))


def fresh_random():
    """Put the shared random generators (drum jitter, noise, strums) back where a fresh run starts them"""
    for m, state in RANDOM_AT_START.items():
        m.RNG.bit_generator.state = copy.deepcopy(state)


def render(fn, out):
    t = time.time()
    fresh_random()
    s, cfg, name = fn()
    y = s.finish(studio.merge(tz.HIPHOP, cfg))
    n = int((s.end + 3.0) * SR)
    y = y[:, :n]
    r = int(2.5 * SR)
    y[:, -r:] *= np.linspace(1, 0, r) ** 2
    gb.write(os.path.join(out, name + '.wav'), y)
    json.dump(dict(title=name, bpm=round(60 / s.beat, 3), beat=s.beat, bpb=s.bpb, cues=sorted(s.cues, key=lambda c: c['t'])),
              open(os.path.join(out, name + '.cues.json'), 'w'), indent=1, ensure_ascii=False)
    I, tp = studio.loudness(y)
    print(f'{name}: {y.shape[1] / SR:.1f} s, {I:.1f} LUFS, {tp:.1f} dBTP, rendered in {time.time() - t:.0f} s', flush=True)


RANDOM_AT_START = {m: copy.deepcopy(m.RNG.bit_generator.state) for m in (gb, band)}

if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    render(fondue, out)

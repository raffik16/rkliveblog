"""Red Eye: the five songs. Explicit; the clean lines stay in ../vocals.json for radio edits.

usage: python3 -I songs.py <out dir> [track numbers...]     3c is Queso's clean edit (TikTok, radio)
Queso also writes '03 Queso.cues.json': every word, cheese, crowd shout and section in seconds, for the video.

All five at Final Approach's 98 BPM and built on its sound: a layered stadium kit, a sliding 808, timpani
rolls into the drops, horn stabs, strings, a choir under the second drop, stadium claps at the end. Each keeps
its own signature on top (the whine lead and talkbox, the piano stabs and the fans' LIFTED!, the reggaeton of
Queso, the chipmunk chop, the horn riff and the city roll call). Every chant is a real crowd (hiphop.crowd), not
a gang vocal. Every song runs on the same tight 40-bar map, about 1:41; Queso stretches it to 56 (2:20) for its
eight-bar cheese verse and its twelve-bar world tour of cheeses:

  bar 0       the producer tag                  bars 21-24  build 2
  bars 1-4    build 1                           bars 25-32  drop 2: the hook, everything in
  bars 5-12   drop 1: the hook                  bars 33-36  the escalation: chants, offbeat horns, claps
  bars 13-16  groove: the signature and ad-libs bars 37-38  outro
  bars 17-20  break: drums out, the down        bar 39      the sign-off: "Say cheese, motherfuckers!", "KAY-SO!"
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import hiphop as h  # noqa: E402
from hiphop import N, SR, gb, studio, vox  # noqa: E402
from cut import slug  # noqa: E402
from hiphop import onset  # noqa: E402
from teasers import (ALL, HIPHOP, T, crew, drop_hit, drums, ending, fills, hat_roll, her, horn, keys, pno,  # noqa: E402
                     strings, sub, tag, up_chop)

BPM = 98
BARS = 40
MAP = [('Tag', 0), ('Build', 1), ('Drop', 5), ('Groove', 13), ('Break', 17), ('Build 2', 21), ('Drop 2', 25),
       ('Escalation', 33), ('Outro', 37), ('Sign-off', 39)]
# the map in beats
B1, D1, GR, BR, B2, D2, ESC, OUT, END = 4, 20, 52, 68, 84, 100, 132, 148, 156
FIRE = dict(levels=dict(kick=-12.0, drums=-16.0, sub=-14.5, lead=-19.0, music=-20.5),
            drums_comp=(-22, 4, 4, 70, 0.55), master=dict(lufs=-8.0, clip_db=3.0))


def song(swing=0.05, bars=BARS, sections=MAP):
    s = h.Teaser(BPM, bars, swing)
    for name, bar in sections:
        s.section(name, bar)
    return s


# ------------------------------------------------------------------ the fire, shared
class Fire:
    """Final Approach's production, for any song: prog = 4 chords [(808 root name, [triad])], one per bar"""

    def __init__(self, s, prog):
        self.s, self.prog = s, prog
        self.k, self.k2 = h.kit('stadium'), h.kit('hard')
        self.timp = studio.tom(85, 0.45)

    def chord(self, bar):
        return [N(n) for n in self.prog[bar % len(self.prog)][1]]

    def root(self, bar):
        return N(self.prog[bar % len(self.prog)][0])

    def drums(self, bar0, bars, double=False):
        s, k, k2 = self.s, self.k, self.k2
        pat = dict(kick='x.......x.x...x.' if double else 'x.......x.....x.', snare='....x.......x...',
                   hats='xxxxxxxxxxxxxxxx' if double else 'x.x.x.x.x.x.x.x.', clap='....x.......x...', ohat='..x...x...x...x.')
        drums(s, k, bar0, bars, **pat)
        s.kit(bar0, bars, [(k2['snare'], '....x.......x...', 0.45, 0.15, None), (k2['rim'], '..........x....x', 0.3, -0.25, None)])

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
            for j in range(4):
                horn(self.s, bar * 4 + j + 0.5, self.chord(bar), 0.22, g, bright=1.2)

    def bed(self, bar0, bars, choir=False, g=0.4):
        s = self.s
        for bar in range(bar0, bar0 + bars):
            notes = [m - 12 for m in self.chord(bar)]
            strings(s, bar * 4, notes, 4, g)
            if choir:
                s.add('music', bar * 4, s._memo(('choir', tuple(notes)), lambda notes=notes: h.choir(notes, 4 * s.beat)), 0.5)

    def claps(self, b0, b1):
        for b in np.arange(b0, b1, 0.5):
            self.s.add('drums', float(b), self.k['clap'], 0.5, pan=0.3 * np.sin(b))

    def swell(self, bar, beats=3.5, g=0.6):
        horn(self.s, bar * 4, self.chord(bar), beats, g, bright=0.8)

    def build(self, bar0, gap_shout):
        """The last two bars before a drop: the roll speeding up, a riser, the filter, one beat of nothing"""
        self.s.build(bar0, 2, self.k['snare'], gap=1.0, hp=900, buses=('drums', 'tops', 'sub', 'bass', 'music', 'fx', 'lead'))
        gap_shout(bar0 * 4 + 7)

    def finish(self, bar=39, extra=None, signoff='say_cheese_motherfuckers'):
        s = self.s
        b = bar * 4

        def hit(b):
            horn(s, b, self.chord(0), 3.0, 1.1, bright=1.2)
            s.add('music', b, s._memo(('choir', 'end'), lambda: h.choir([m - 12 for m in self.chord(0)], 4 * s.beat)), 0.6)
            sub(s, b, self.root(0), 3)
            if extra:
                extra(b)
        ending(s, self.k, bar, chord_fn=hit, signoff=signoff)


def chant(s, beat, line, her_ids=(), gain=1.1):
    """A crowd shout: every crew take of the line, plus hers if she has it"""
    def make():
        return h.stack(T.crew(line) + [T.clip(i, 0.02, 0.1) for i in her_ids])
    y, lead = s._memo(('chant', line, tuple(her_ids)), make)
    s.vocal(beat, (y, lead), gain, 0.0, 0.08, 0.0, processed=True)


def stutter(s, beat, line, who=ALL, beats=(0, 0.5, 1, 1.25, 1.5, 1.75), length=0.32):
    """The first syllable of a shout, chopped and speeding up"""
    y, lead = s._memo(('stack', line, who), lambda: h.stack(T.crew(line, who)))
    chop = (y[:, :int((lead + length) * SR)].copy(), lead)
    for j, b in enumerate(beats):
        s.vocal(beat + b, chop, 0.6 + 0.08 * j, processed=True)


def glide(s, notes, gain=0.8, cutoff=3800, vib=0.3):
    s.add('lead', 0, studio.glide_line([(b, N(n), d) for b, n, d in notes], s.beat, s.n, glide=0.09, vib=vib, vib_hz=5.8,
                                        voices=((0, 0, 0.0), (1, 5, 0.0)), cutoff=cutoff, drive=1.4), gain)


def shift_notes(notes, by):
    return [(b + by, n, d) for b, n, d in notes]


# ------------------------------------------------------------------ the crowd
def whoas():
    return [T.clip(f'design_crew_b_{k}.whoa', 0.02, 0.1) for k in range(3)]


def fans(s, beat, takes, loud=1.0, key='fans', seed=0, cheer=True):
    """Real fans shouting a line (hiphop.crowd). loud 0.5: a smaller crowd further back at half the level;
    loud 1.0: the whole place, forty voices, and a cheer after it"""
    big = loud > 0.75
    y, lead = s._memo((key, big, seed), lambda: h.crowd(takes(), n=40 if big else 16, seed=seed + 100 * big,
                                                         far=0.45 if big else 0.85, room=0.4 if big else 0.6))
    s.vocal(beat, (y, lead), (1.5 if big else 0.9) * loud, 0.0, 0.06, 0.0, processed=True)   # 0.45 against 1.5: 10 dB
    if cheer and big:
        r = s._memo(('roar', seed), lambda: gb.widen(h.roar(2.4, seed, whoas()), 20, 0.9))
        s.vocal(beat + 1.0, (r, 0.0), 0.45, 0.0, 0.1, processed=True)


def her_line(text, files=('her_x13_round4.', 'her_x12_round3.')):
    """One of her round-three or round-four lines, found by its first words"""
    for f in files:
        for i, e in T.ix.items():
            if i.startswith(f) and e['text'].startswith(text):
                return i
    raise KeyError(text)


# ------------------------------------------------------------------ cues: what the music video needs to know
CUES = []
SHOW = {'Kay-so': 'Queso'}          # her phonetic spellings, as the screen spells them


def cue(s, beat, kind, **kw):
    CUES.append(dict(t=round(float(s.time(beat)), 4), kind=kind, **kw))


def said(s, beat, y, id_, sentence=None, pre=0.03, ratio=1.0, kind='line', **kw):
    """Cue a line with every word's time in the song. y is the clip as it was placed (her() puts its onset on
    the beat); it was cut from index entry id_ (one sentence of it, or all of it) starting `pre` seconds before
    its first word, then time-stretched by `ratio`."""
    e = T.ix[id_]
    if sentence is None:
        ws, first = e['words'], e['t0']
    else:
        sents = T.sentences(id_)
        k = sum(len(h.WORD.findall(t)) for t, _, _ in sents[:sentence])
        ws = e['words'][k:k + len(h.WORD.findall(sents[sentence][0]))]
        first = ws[0]['t0']
    cut0 = max(0.0, first - pre)
    start = float(s.time(beat)) - onset(np.asarray(y, float))
    words = [dict(w=SHOW.get(w['w'], w['w']), t=round(start + (w['t0'] - cut0) * ratio, 3),
                  e=round(start + (w['t1'] - cut0) * ratio, 3)) for w in ws]
    CUES.append(dict(t=words[0]['t'], kind=kind, text=' '.join(w['w'] for w in words), words=words, **kw))


def shout(s, beat, text, loud=1.0, **kw):
    cue(s, beat, 'crowd', text=text, loud=loud, **kw)


# ------------------------------------------------------------------ the Latin side: reggaeton under the fire
def dembow(s, f, bar0, bars, g=1.0, kick=True, backbeat=0.0):
    """Boom-ch-boom-chick: the kick on every beat, the snare on the 3-3-2 (steps 3, 6, 11, 14); backbeat adds
    the stadium snare and clap on 2 and 4 for the fire sections"""
    k, k2 = f.k, f.k2
    parts = [(k2['snare'], '...x..x....x..x.', 0.8 * g, 0.08, None), (k2['rim'], '...x..x....x..x.', 0.35 * g, -0.25, None),
             (k['hat'], 'x.x.x.x.x.x.x.x.', 0.4 * g, 0.25, None, 'tops'), (k['ohat'], '..x...x...x...x.', 0.22 * g, -0.2, None, 'tops')]
    if kick:
        parts.insert(0, (k['kick'], 'x...x...x...x...', 1.0, 0, 'kick'))
    if backbeat:
        parts += [(k['snare'], '....x.......x...', backbeat * g, 0, None), (k['clap'], '....x.......x...', 0.5 * backbeat * g, 0, None)]
    s.kit(bar0, bars, parts)


def latin(s, bar0, bars, g=1.0, congas=True):
    """A guiro on every beat (long on the beat, short on the and), congas answering, a timbale on the 4-and"""
    gl, gs = s._memo('guiro_l', lambda: h.guiro(0.16)), s._memo('guiro_s', lambda: h.guiro(0.06, 60))
    hi = s._memo('tim_hi', lambda: h.timbale(640))
    cg, cl = s._memo('conga', lambda: studio.conga(330, 0.13)), s._memo('conga_lo', lambda: studio.conga(230, 0.16))
    for bar in range(bar0, bar0 + bars):
        b = bar * 4
        for j in range(4):
            s.add('tops', b + j, gl, 0.3 * g, pan=-0.45)
            s.add('tops', b + j + 0.5, gs, 0.2 * g, pan=-0.45)
        if congas:
            for st, snd, gg in ((4, cg, 0.45), (7, cl, 0.35), (12, cg, 0.45), (14, cl, 0.4), (15, cl, 0.35)):
                s.add('drums', b + st / 4, snd, gg * g, pan=0.4)
        s.add('drums', b + 3.5, hi, 0.28 * g, pan=0.3)


def timbales(s, bar, g=0.6):
    """A timbale fill across the last beat of a bar, high and low, into the next phrase"""
    hi, lo = s._memo('tim_hi', lambda: h.timbale(640)), s._memo('tim_lo', lambda: h.timbale(440, 0.26))
    for j, st in enumerate((12, 13, 14, 15, 15.5)):
        s.add('drums', bar * 4 + st / 4, hi if j % 2 == 0 else lo, g * (0.6 + 0.12 * j), pan=0.3 if j % 2 == 0 else -0.15)


def tresillo(s, f, bar0, bars, gain=0.9):
    """The reggaeton 808: short and rhythmic on the 3-3-2, sliding up an octave into every other bar"""
    notes = []
    for bar in range(bar0, bar0 + bars):
        r, b = f.root(bar), bar * 4
        notes += [(b, r, 1.25), (b + 1.5, r, 1.25)]
        notes += [(b + 3, r, 0.5), (b + 3.5, r + 12, 0.4)] if bar % 2 else [(b + 3, r, 0.75)]
    s.add('sub', 0, studio.sub_line(notes, s.beat, s.n, drive=2.4, glide=0.06), gain)


def plucks(s, f, bar0, bars, g=0.45):
    """The sad pluck: the chord picked in eighths, a dotted-eighth echo behind it"""
    for bar in range(bar0, bar0 + bars):
        ch = f.chord(bar)
        for j, m in enumerate([ch[0], ch[2], ch[1], ch[2], ch[0] + 12, ch[2], ch[1], ch[2]]):
            y = s._memo(('pl', m), lambda m=m: gb.pluck(m, 0.9 * s.beat, 0.9))
            b = bar * 4 + j * 0.5
            s.add('music', b, y, g, pan=0.15 * (-1) ** j)
            s.add('music', b + 0.75, y, g * 0.3, pan=-0.4 * (-1) ** j)
            s.add('mrev', b, y, g * 0.3)


# ================================================================== 1 · Wheels Up: G-funk on fire, E-flat minor
def wheels_up():
    s = song(0.08)
    f = Fire(s, [('Eb1', ['Eb4', 'Gb4', 'Bb4']), ('Ab1', ['Eb4', 'Ab4', 'B4'])] * 2)
    Ebm9, Abm9 = [N(n) for n in ('Eb3', 'Gb3', 'Bb3', 'Db4', 'F4')], [N(n) for n in ('Ab3', 'B3', 'Eb4', 'Gb4', 'Bb4')]
    for bar in range(0, 39):
        c = Ebm9 if bar % 2 == 0 else Abm9
        keys(s, bar * 4, c, 1.5, 0.85 if 17 <= bar < 21 else 0.7)
        keys(s, bar * 4 + 2.5, c, 1.0, 0.5)
    s.sweeps += [('music', 0, 18, 500, 9000, 'lp'), ('music', BR, BR + 8, 9000, 1400, 'lp'), ('music', BR + 8, D2 - 2, 1400, 9000, 'lp')]
    lead = [(22.5, 'Bb5', .5), (23, 'Db6', .5), (23.5, 'Eb6', 1.5), (30.5, 'Db6', .5), (31, 'Bb5', .5), (31.5, 'Ab5', .5),
            (32, 'Bb5', 1.5), (38.5, 'Bb5', .5), (39, 'Db6', .5), (39.5, 'F6', .5), (40, 'Eb6', 2.0)]
    solo = [(52.5, 'Bb5', .5), (53, 'Db6', .5), (53.5, 'Eb6', 1), (54.5, 'F6', .5), (55, 'Eb6', .5), (55.5, 'Db6', 1.5),
            (60.5, 'Bb5', .5), (61, 'Db6', .5), (61.5, 'Eb6', .5), (62, 'Gb6', 1), (63, 'F6', .5), (63.5, 'Eb6', 1.5),
            (64.5, 'Db6', .5), (65, 'Eb6', .5), (65.5, 'Bb5', 2)]
    glide(s, lead + solo + shift_notes(lead, D2 - D1))
    tb = s._memo('tb', lambda: h.talkbox(T, 'her_01_wheels_up.2', [N(n) for n in ('Bb4', 'Db5', 'Bb4', 'Eb5', 'Db5', 'Bb4', 'Ab4', 'Ab4', 'Bb4')], s.beat))
    e = T.ix['her_01_wheels_up.2']
    w = e['words']
    piece = lambda a, b: tb[int((w[a]['t0'] - e['t0']) * SR):int((w[b]['t1'] - e['t0'] + 0.35) * SR)].copy()
    wheels_tb, catch_tb = piece(0, 1), piece(4, 8)

    def hook(at):
        for i, b in enumerate((0, 8)):
            her(s, at + b, h.sung(T.sentence('her_01_wheels_up.1', i), 3, 'minor', 0.7), 1.0, verb=0.15, dbl=0.45)
        for i, b in enumerate((16, 24)):
            her(s, at + b, h.sung(T.sentence('her_x01_wheels_up.1', i), 3, 'minor', 0.7), 1.0, verb=0.15, dbl=0.45)
        for b in (6, 14):
            s.add('lead', at + b, wheels_tb, 0.95)
        crew(s, at + 12.5, 'red_eye', ('crew_b',))
        crew(s, at + 21.5, 'top_down', ('crew_b',))
        crew(s, at + 29.5, 'wheels_the_fuck_up', ('crew_a',), 1.1)

    # build 1: the captain, the countdown over timpani, one beat of nothing, WHEELS UP
    tag(s, 0.0)
    her(s, 4.5, T.clip('design_captain_0.flight_attendants_prepare_for_takeoff'), 0.85, verb=0.2)
    s.kit(1, 4, [(f.k['hat'], 'x.x.x.x.x.x.x.x.', 0.35, 0.25, None, 'tops')])
    for b, line in ((8, 'three'), (12, 'two'), (16, 'one')):
        crew(s, b, line, ('crew_a',))
    f.roll(12, 7)
    f.swell(4, 3.0, 0.5)
    f.build(3, lambda b: crew(s, b, 'wheels_up', ('crew_a',), 1.15))
    # drop 1 and groove
    f.drums(5, 12)
    f.eightoeight(5, 12)
    hook(D1)
    drop_hit(s, D1, f.root(0))
    fills(s, f.k, (8, 12, 16))
    hat_roll(s, f.k, 35)
    her(s, 58, T.clip('her_01_wheels_up.3'), 0.95, verb=0.2)
    crew(s, 62, 'lift_off', ('crew_a',))
    chant(s, 66.5, 'kay_so')
    # break: the talkbox sings the whole line over the Rhodes
    s.kit(17, 4, [(f.k['hat'], 'x.x.x.x.x.x.x.x.', 0.28, 0.25, None, 'tops')])
    s.add('lead', BR, tb, 0.95)
    her(s, 78, T.clip('her_x01_wheels_up.2'), 0.9, verb=0.25, dly=0.3)
    # build 2: the countdown again, faster, and LIFT OFF
    f.drums(21, 2)
    for b, line in ((88, 'three'), (92, 'two'), (96, 'one')):
        crew(s, b, line, ('crew_a',))
    chant(s, 94.5, 'fuck_it', gain=0.9)
    f.roll(88, 11)
    f.build(23, lambda b: crew(s, b, 'lift_off', ('crew_a',), 1.2))
    # drop 2: the hook with the choir under it, then the escalation
    f.drums(25, 8)
    f.drums(33, 4, double=True)
    f.eightoeight(25, 12)
    f.bed(25, 12, choir=True)
    hook(D2)
    drop_hit(s, D2, f.root(0))
    drop_hit(s, ESC, f.root(0), impact=False)
    f.stabs(33, 4)
    crew(s, ESC, 'wheels_up', ('crew_a',), 1.15)
    s.add('lead', ESC + 6, wheels_tb, 0.95)
    chant(s, ESC + 10, 'kay_so')
    crew(s, ESC + 13.5, 'wheels_the_fuck_up', ('crew_a',), 1.15)
    timbales(s, 36)
    f.claps(ESC + 8, OUT)
    fills(s, f.k, (28, 32))
    hat_roll(s, f.k, 115)
    # outro: no kick, the talkbox catches the air
    drums(s, f.k, 37, 2, '................', '....x.......x...', 'x.x.x.x.x.x.x.x.')
    s.add('lead', OUT, catch_tb, 0.9)
    f.finish(extra=lambda b: keys(s, b, Ebm9, 4, 0.8))
    return s, dict(FIRE, levels=dict(FIRE['levels'], lead=-20.5))


# ================================================================== 2 · Lifted: the stadium anthem on fire, C minor
def lifted():
    s = song(0.05)
    f = Fire(s, [('C2', ['C4', 'Eb4', 'G4']), ('Ab1', ['C4', 'Eb4', 'Ab4']), ('Eb2', ['Eb4', 'G4', 'Bb4']), ('Bb1', ['D4', 'F4', 'Bb4'])])
    prog = [['C3', 'G3', 'C4', 'Eb4', 'G4'], ['Ab2', 'Eb3', 'Ab3', 'C4', 'Eb4'], ['Eb3', 'Bb3', 'Eb4', 'G4', 'Bb4'],
            ['Bb2', 'F3', 'Bb3', 'D4', 'F4']]
    for bar in range(0, 39):
        notes = [N(n) for n in prog[bar % 4]]
        if 17 <= bar < 21:
            y = s._memo(('held', bar % 4), lambda notes=notes: sum(h.piano(m, 3.5 * s.beat, 0.7) for m in notes) / 3)
            s.add('music', bar * 4, y, 0.8)
            s.add('mrev', bar * 4, y, 0.4)
            continue
        for b in (0, 1.5, 3):
            y = s._memo(('stab', bar % 4), lambda notes=notes: sum(h.piano(m, 0.35 * s.beat, 0.9) for m in notes) / 3)
            s.add('music', bar * 4 + b, y, 0.8)
            s.add('mrev', bar * 4 + b, y, 0.3)
    s.sweeps += [('music', 0, 18, 400, 10000, 'lp'), ('music', B2, D2 - 2, 1200, 10000, 'lp')]
    ups = s._memo('ups', lambda: h.stack([up_chop('crew_a', i) for i in range(3)], octave=0.25))
    lift = ('her_x10_round2.0', 'her_x10_round2.1')

    def lifted():
        return T.crew('lifted') + [T.clip(i, 0.02, 0.1) for i in lift]

    def up_build(b0):
        beats = [b0 + j for j in range(8)] + [b0 + 8 + j * 0.5 for j in range(8)] + [b0 + 12 + j * 0.25 for j in range(8)]
        for j, b in enumerate(beats):
            s.vocal(b, ups, 0.55 + 0.45 * j / len(beats), processed=True)

    def hook(at, big=False):
        lines = [(0, T.clip('her_03_altitude.0')), (4, T.clip('her_03_altitude.1')), (8, T.sentence('her_x03_altitude.0', 0)),
                 (16, T.sentence('her_x03_altitude.0', 1)), (24, T.clip('her_x03_altitude.1')), (28, T.clip('her_03_altitude.4'))]
        for b, y in lines:
            her(s, at + b, y, 1.0, verb=0.15, dbl=0.4)
        for b, loud in ((2, 1.0), (6, 0.5), (14, 1.0), (26, 0.5), (30, 1.0)):   # the fans answer in pairs: half, then all
            fans(s, at + b, lifted, loud, 'lifted', b % 3)
        crew(s, at + 22, 'too_fucking_high', ('crew_b',), 1.05)

    tag(s, 0.0)
    up_build(B1)
    f.roll(12, 6)
    her(s, 18, T.clip('her_x03_altitude.1'), 1.0, verb=0.2)
    f.build(3, lambda b: fans(s, b, lifted, 0.5, 'lifted', 5, cheer=False))
    f.drums(5, 12)
    f.eightoeight(5, 12)
    hook(D1)
    drop_hit(s, D1, f.root(0))
    fills(s, f.k, (8, 12, 16))
    hat_roll(s, f.k, 35)
    # groove: the fans, half then all; congas, a guiro and timbales under it
    fans(s, 54, lifted, 0.5, 'lifted', 6)
    fans(s, 62, lifted, 1.0, 'lifted', 6)
    crew(s, 58, 'louder', ('crew_a',))
    latin(s, 13, 4, 0.8)
    timbales(s, 16)
    chant(s, 66.5, 'kay_so')
    # break: the chords held, strings, her laughing at the altitude
    f.bed(17, 4, g=0.45)
    her(s, 74, T.clip('her_x03_altitude.2', 0.02, 0.4), 0.9, verb=0.4, dly=0.45)
    # build 2
    up_build(B2)
    f.roll(88, 10)
    her(s, 98, T.clip('her_03_altitude.3'), 1.0, verb=0.2)
    f.build(23, lambda b: fans(s, b, lifted, 0.5, 'lifted', 5, cheer=False))
    # drop 2 and the escalation
    f.drums(25, 8)
    f.drums(33, 4, double=True)
    f.eightoeight(25, 12)
    f.bed(25, 12, choir=True)
    hook(D2, big=True)
    drop_hit(s, D2, f.root(0))
    drop_hit(s, ESC, f.root(0), impact=False)
    f.stabs(33, 4)
    for j, b in enumerate((ESC + 2, ESC + 6, ESC + 10, ESC + 14)):
        fans(s, b, lifted, (0.5, 1.0)[j % 2], 'lifted', 7 + j % 2)
    crew(s, ESC + 12, 'thirty_thousand', ('crew_b',))
    latin(s, 33, 4, 0.7, congas=False)
    timbales(s, 36)
    f.claps(ESC + 8, OUT)
    fills(s, f.k, (28, 32))
    hat_roll(s, f.k, 115)
    drums(s, f.k, 37, 2, '................', '....x.......x...', 'x.x.x.x.x.x.x.x.')
    f.finish(extra=lambda b: pno(s, b, N('C3'), 4, 0.9))
    return s, dict(FIRE, levels=dict(FIRE['levels'], music=-20.0))


# ================================================================== 3 · Queso: reggaeton on fire, D minor
QMAP = [('Tag', 0), ('Build', 1), ('Drop', 5), ('Groove', 13), ('Break', 21), ('Build 2', 25), ('Drop 2', 29),
        ('World tour', 37), ('Escalation', 49), ('Outro', 53), ('Sign-off', 55)]
VERSE = [('Parmigiano', 3.5, 'parmigiano'), ('Roquefort', None, 'roquefort'), ('Manchego', None, 'manchego'),
         ('Oaxaca', None, 'oaxaca'), ('Époisses', 3.5, 'epoisses')]
# the world tour, east from Mexico round the world and home to California: her line, the crowd's answer, the cheese
TOUR = [('Kay-so fresco', 'mexico', 'queso-fresco'), ('Kay-so del', 'puerto_rico', 'queso-del-pais'),
        ('Ko-ahl-yo', 'brasil', 'coalho'), ('Wah-rah', 'nigeria', 'wara'), ('Doh-mee', 'egypt', 'domiati'),
        ('Halloumi', 'cyprus', 'halloumi'), ('Feta', 'greece', 'feta'), ('Raclette', 'switzerland', 'raclette'),
        ('Oss-tsi', 'poland', 'oscypek'), ('Broo-nost', 'norway', 'brunost'), ('Sool-goo', 'georgia', 'sulguni'),
        ('Paneer', 'india', 'paneer'), ('Chur-pee', 'nepal', 'chhurpi'), ('Roo-bing', 'china', 'rubing'),
        ('Keh-song', 'philippines', 'kesong-puti'), ('Monterey', 'california', 'monterey-jack')]
WHERE = {'mexico': '¡MÉXICO!', 'puerto_rico': '¡PUERTO RICO!', 'brasil': 'BRASIL!', 'nigeria': 'NIGERIA!',
         'egypt': 'EGYPT!', 'cyprus': 'CYPRUS!', 'greece': 'GREECE!', 'switzerland': 'SWITZERLAND!', 'poland': 'POLAND!',
         'norway': 'NORWAY!', 'georgia': 'GEORGIA!', 'india': 'INDIA!', 'nepal': 'NEPAL!', 'china': 'CHINA!',
         'philippines': 'PHILIPPINES!', 'california': 'CALIFORNIA!'}
ROLL = [('Brie', 'brie'), ('Gouda', 'gouda'), ('Gruy', 'gruyere'), ('Comt', 'comte'), ('Camembert', 'camembert'),
        ('Cheddar', 'cheddar'), ('Burrata', 'burrata'), ('Gorgonzola', 'gorgonzola'), ('Stilton', 'stilton'),
        ('Cotija', 'cotija'), ('Pecorino', 'pecorino'), ('Mozzarella', 'mozzarella')]


def queso(clean=False):
    """A love song to cheese and a world tour of 34 of them, 56 bars (2:20). Drop 1 is reggaeton (dembow, the
    3-3-2 808, the sad pluck, guiro, congas, timbales); drop 2 is the fire on top of it (the stadium backbeat, the
    sliding 808, the choir, the horn stabs). Then the world tour: she names a cheese, the crowd shouts where it's
    from, a pair every three beats, so the pairs roll across the bar lines against the dembow (three against
    four); the beat builds back to the fire under it. The escalation is the roll call, three cheeses a bar and the
    crowd's QUESO!. clean: the TikTok and radio edit (the Époisses line and the sign-off)."""
    s = song(0.06, 56, QMAP)
    f = Fire(s, [('D2', ['D4', 'F4', 'A4']), ('Bb1', ['D4', 'F4', 'Bb4']), ('F2', ['C4', 'F4', 'A4']), ('C2', ['C4', 'E4', 'G4'])])
    d1, gr, br, b2, d2, wt, esc, out, end = 20, 52, 84, 100, 116, 148, 196, 212, 220
    for name, bar in QMAP:
        cue(s, bar * 4, 'section', name=name)

    def kay():
        return T.crew('kay_so')

    def sung(i):   # up a fourth to sit on D, then the tuned reggaeton sound
        return s._memo(('qhook', i), lambda: h.sung(vox.shift(T.sentence('her_x11_queso.0', i), 5), 2, 'minor', 0.9))

    def line(beat, text, most=None, kind='line', gain=1.0, **kw):
        """One of her round-three or round-four lines on the beat, fitted to `most` seconds if it runs longer"""
        id_ = her_line(text)
        y = T.clip(id_, 0.02, 0.2)
        ratio = 1.0
        if most and len(y) / SR > most:
            ratio = most / (len(y) / SR)
            y = h.fit(y, most)
        her(s, beat, y, gain, **kw)
        said(s, beat, y, id_, pre=0.02, ratio=ratio, kind=kind)

    def gap(bar0):
        cue(s, bar0 * 4 + 7, 'gap', until=round(float(s.time(bar0 * 4 + 8)), 4))

    def stutters(beat):
        stutter(s, beat, 'kay_so')
        for j, b in enumerate((0, 0.5, 1, 1.25, 1.5, 1.75)):
            cue(s, beat + b, 'stutter', text='QUE-', n=j)          # spelled for the screen; the voice says Kay-

    def hook(at, big=False):
        for i, b in enumerate((0, 8, 16, 24)):
            y = sung(i)
            her(s, at + b, y, 1.0, verb=0.2, dly=0.12, dbl=0.45, octave=0.2)
            said(s, at + b, y, 'her_x11_queso.0', sentence=i, pre=0.04, kind='hook', n=i)
        fans(s, at + 6, kay, 0.5, 'kayso', 0)
        shout(s, at + 6, '¡QUESO!', 0.5)
        line(at + 13, '¡Qué rico', kind='adlib', gain=0.9, verb=0.15)
        if big:
            crew(s, at + 21, 'dale', ('crew_a',), 1.05)
            shout(s, at + 21, '¡DALE!', 0.8)
            line(at + 29.5, 'Around the world', kind='adlib', gain=1.05, verb=0.15, dbl=0.35)
            r = s._memo(('roar', 9), lambda: gb.widen(h.roar(2.4, 9, whoas()), 20, 0.9))
            s.vocal(at + 30, (r, 0.0), 0.4, 0.0, 0.1, processed=True)
        else:
            crew(s, at + 21, 'extra_cheese', ('crew_b',))
            shout(s, at + 21, 'EXTRA CHEESE!', 0.8)
            fans(s, at + 30, kay, 1.0, 'kayso', 1)
            shout(s, at + 30, '¡QUESO!', 1.0)

    # build 1: the pluck opening up, the captain, the timpani, the crowd's Queso! stuttering, the gap, the crowd
    tag(s, 0.0)
    said(s, 0.0, T.clip('her_00_tag.0', 0.02, 0.4), 'her_00_tag.0', pre=0.02, kind='tag')
    s.sweeps += [('music', 0, 18, 350, 9000, 'lp')]
    plucks(s, f, 1, 4, 0.5)
    y = T.clip('captain_x1.folks_we_re_over_the_rockies_the_cheese_.0')
    her(s, 4.5, y, 0.85, verb=0.2)
    said(s, 4.5, y, 'captain_x1.folks_we_re_over_the_rockies_the_cheese_.0', kind='captain')
    latin(s, 3, 2, 0.6, congas=False)
    f.roll(12, 7)
    stutters(16)
    f.build(3, lambda b: fans(s, b, kay, 1.0, 'kayso', 2, cheer=False))
    gap(3)
    shout(s, 19, '¡QUESO!', 1.0)
    # drop 1: reggaeton
    dembow(s, f, 5, 8)
    latin(s, 5, 8)
    tresillo(s, f, 5, 8)
    plucks(s, f, 5, 8, 0.42)
    f.bed(5, 8, g=0.28)
    hook(d1)
    drop_hit(s, d1, f.root(0))
    cue(s, d1, 'hit')
    for bar in (8, 12):
        timbales(s, bar)
    # groove: the cheese verse, a line every bar and a half
    dembow(s, f, 13, 8, 0.9)
    latin(s, 13, 8, 0.9)
    tresillo(s, f, 13, 8, 0.85)
    plucks(s, f, 13, 8, 0.38)
    for j, (w, most, key) in enumerate(VERSE):
        if key == 'epoisses':
            w = 'Époisses stinks like a gym' if clean else 'Époisses stinks like hell'
        line(gr + 6 * j, w, most, kind='verse', verb=0.1, dbl=0.3)
        cue(s, gr + 6 * j, 'cheese', key=key, slot='verse')
    crew(s, gr + 30, 'wepa', ('crew_a',), 1.05)
    shout(s, gr + 30, '¡WEPA!', 0.8)
    for bar in (16, 20):
        timbales(s, bar)
    # break: drums out, the down: the choir and strings, the pluck, Abuela
    f.bed(21, 4, choir=True, g=0.45)
    plucks(s, f, 21, 4, 0.32)
    line(br + 0.5, 'Abuela', kind='break', gain=0.95, verb=0.45, dly=0.3)
    cue(s, br + 0.5, 'cheese', key='minas', slot='break')
    # build 2: her whisper about the holes, the timpani, the stutter, the gap, the crowd
    plucks(s, f, 25, 4, 0.42)
    latin(s, 25, 4, 0.6, congas=False)
    line(b2 + 0.5, 'The holes', kind='whisper', verb=0.25, dly=0.3)
    cue(s, b2 + 0.5, 'cheese', key='emmental', slot='whisper')
    f.roll(b2 + 8, 7)
    stutters(b2 + 12)
    f.build(27, lambda b: fans(s, b, kay, 1.0, 'kayso', 3, cheer=False))
    gap(27)
    shout(s, 115, '¡QUESO!', 1.0)
    # drop 2: the fire on top of the reggaeton
    dembow(s, f, 29, 8, 1.0, backbeat=0.5)
    latin(s, 29, 8)
    f.eightoeight(29, 8)
    plucks(s, f, 29, 8, 0.38)
    f.bed(29, 8, choir=True)
    f.stabs(29, 8, 0.35)
    hook(d2, big=True)
    drop_hit(s, d2, f.root(0))
    cue(s, d2, 'hit')
    for bar in (32, 36):
        timbales(s, bar)
    # the world tour: the reggaeton groove again, building back to the fire by its last four bars
    s.rev_crash(wt, 2.0, 0.45)
    dembow(s, f, 37, 4, 0.95)
    dembow(s, f, 41, 4, 1.0, backbeat=0.35)
    dembow(s, f, 45, 4, 1.0, backbeat=0.55)
    latin(s, 37, 12, 0.9)
    tresillo(s, f, 37, 8, 0.85)
    f.eightoeight(45, 4)
    plucks(s, f, 37, 12, 0.36)
    f.stabs(41, 8, 0.3)
    f.bed(45, 4, choir=True, g=0.35)
    for bar in (40, 44, 48):
        timbales(s, bar)
    for i, (who, where, key) in enumerate(TOUR):
        b = wt + 3 * i
        line(b, who, 1.0, kind='tour', gain=1.05, verb=0.08, dbl=0.3)
        cue(s, b, 'cheese', key=key, slot='tour')
        takes = lambda where=where: [h.fit(y, 0.8) if len(y) / SR > 0.8 else y for y in T.crew(where)]
        fans(s, b + 1.75, takes, 0.8, 'where-' + where, i, cheer=False)
        shout(s, b + 1.75, WHERE[where], 0.8, key=key)
    # escalation: the roll call of cheeses, three a bar, the crowd answering louder each time
    dembow(s, f, 49, 4, 1.05, backbeat=0.6)
    s.kit(49, 4, [(f.k['hat'], 'xxxxxxxxxxxxxxxx', 0.28, 0.25, None, 'tops')])
    latin(s, 49, 4)
    f.eightoeight(49, 4)
    f.stabs(49, 4, 0.45)
    f.bed(49, 4, choir=True)
    drop_hit(s, esc, f.root(0), impact=False)
    cue(s, esc, 'hit')
    for i, (who, key) in enumerate(ROLL):
        bar, j = divmod(i, 3)
        line(esc + bar * 4 + j, who, 0.6, kind='roll', gain=1.05, verb=0.08, dbl=0.35)
        cue(s, esc + bar * 4 + j, 'cheese', key=key, slot='roll')
    for bar, loud in enumerate((0.5, 1.0, 0.5, 1.0)):
        fans(s, esc + bar * 4 + 3, kay, loud, 'kayso', 4 + bar, cheer=bar == 3)
        shout(s, esc + bar * 4 + 3, '¡QUESO!', loud)
    f.claps(esc + 8, out)
    timbales(s, 52)
    # outro: no kick; the pluck and the dembow snare; the last thing she says
    drums(s, f.k, 53, 2, '................', '...x..x....x..x.', 'x.x.x.x.x.x.x.x.')
    plucks(s, f, 53, 2, 0.5)
    latin(s, 53, 2, 0.7)
    line(out + 0.5, 'Some things', kind='outro', verb=0.5, dly=0.35)
    signoff = 'say_cheese_everybody' if clean else 'say_cheese_motherfuckers'
    f.finish(bar=55, signoff=signoff)
    cue(s, end, 'hit')
    shout(s, end + 0.5, 'SAY CHEESE, EVERYBODY!' if clean else 'SAY CHEESE, MOTHERF*CKERS!', 1.0, signoff=True)
    shout(s, end + 3.5, '¡QUESO!', 1.0, final=True)
    return s, dict(FIRE, levels=dict(FIRE['levels'], music=-20.0, tops=-25.0))


# ================================================================== 4 · Red Eye Lit: chipmunk soul on fire, B-flat major
def red_eye_lit():
    s = song(0.08)
    f = Fire(s, [('Bb1', ['Bb3', 'D4', 'F4']), ('G1', ['Bb3', 'D4', 'G4']), ('Eb2', ['Bb3', 'Eb4', 'G4']), ('F1', ['A3', 'C4', 'F4'])])
    prog = [['Bb3', 'D4', 'F4', 'A4'], ['G3', 'Bb3', 'D4', 'F4'], ['Eb3', 'G3', 'Bb3', 'D4'], ['F3', 'A3', 'C4', 'Eb4']]
    for bar in range(0, 39):
        keys(s, bar * 4, [N(n) for n in prog[bar % 4]], 3.0, 0.55 if 17 <= bar < 21 else 0.45)
    s.add('amb', 0, gb.crackle(int(BARS * 4 * s.beat * SR)), 1.0)
    chops = [s._memo(('chop', i), lambda i=i: h.chipmunk(h.sung(T.sentence('her_x07_red_eye.0', i), 10, 'major', 0.8)))
             for i in range(2)]
    red = s._memo('red', lambda: h.chipmunk(h.sung(T.word('her_x07_red_eye.0', 0), 10, 'major', 0.8)))
    lit = ('her_x10_round2.2',)

    def red_stutter(b0):
        for b in [b0, b0 + 1, b0 + 2, b0 + 3] + [b0 + 4 + j * 0.5 for j in range(8)] + [b0 + 8 + j * 0.25 for j in range(12)]:
            s.add('lead', b, red, 0.75)

    def chop_at(bar, i, g=1.0):
        s.add('lead', bar * 4, chops[i % 2], g)
        s.add('mrev', bar * 4, chops[i % 2], 0.2 * g)

    def horns(bar0, bars):
        for bar in range(bar0, bar0 + bars, 2):
            horn(s, bar * 4, [N('Bb3'), N('D4'), N('F4')], 0.5, 0.8)
            horn(s, bar * 4 + 2.5, [N('Bb3'), N('D4'), N('F4')], 0.25, 0.6)
            horn(s, bar * 4 + 7.5, [N('A3'), N('C4'), N('F4')], 0.5, 0.7)

    tag(s, 0.0)
    her(s, 4, T.clip('her_07_red_eye.2'), 1.0, verb=0.2)
    red_stutter(8)
    f.roll(12, 7)
    f.swell(4, 3.0, 0.6)
    f.build(3, lambda b: crew(s, b, 'still_up', ('crew_a',), 1.15))
    # drop 1 and groove
    f.drums(5, 12)
    f.eightoeight(5, 12)
    for i, bar in enumerate((5, 7, 9, 13, 15)):
        chop_at(bar, i)
    horns(5, 12)
    crew(s, 26.5, 'up_all_fucking_night', ('crew_b',), 1.05)
    crew(s, 42.5, 'morning', ('crew_a',))
    her(s, 44, T.clip('her_x07_red_eye.1'), 1.0, verb=0.18, dbl=0.4)
    crew(s, 50.5, 'damn', ('crew_b',))
    drop_hit(s, D1, f.root(0))
    fills(s, f.k, (8, 12, 16))
    hat_roll(s, f.k, 35)
    chant(s, 58.5, 'red_eye_lit', lit)
    chant(s, 66.5, 'kay_so')
    # break: the chop alone, filtered; her line in the room
    for i, bar in enumerate((17, 19)):
        chop_at(bar, i, 0.8)
    s.sweeps.append(('lead', BR, B2, 900, 6000, 'lp'))
    her(s, 76, T.clip('her_x07_red_eye.1', 0.02, 0.4), 0.9, verb=0.45, dly=0.3)
    # build 2
    red_stutter(88)
    f.roll(88, 10)
    f.swell(23, 3.0, 0.7)
    f.build(23, lambda b: crew(s, b, 'still_up', ('crew_a',), 1.2))
    # drop 2 and the escalation
    f.drums(25, 8)
    f.drums(33, 4, double=True)
    f.eightoeight(25, 12)
    f.bed(25, 12, choir=True)
    for i, bar in enumerate((25, 27, 29, 31)):
        chop_at(bar, i)
    horns(25, 8)
    f.stabs(33, 4)
    for b in (106, 122):
        chant(s, b, 'red_eye_lit', lit)
    crew(s, 114.5, 'up_all_fucking_night', ('crew_b',))
    her(s, 124, T.clip('her_x07_red_eye.1'), 1.0, verb=0.18, dbl=0.45)
    drop_hit(s, D2, f.root(0))
    drop_hit(s, ESC, f.root(0), impact=False)
    chant(s, ESC + 2, 'red_eye_lit', lit, 1.15)
    crew(s, ESC + 8.5, 'morning', ('crew_a',))
    crew(s, ESC + 5, 'wepa', ('crew_a',))
    timbales(s, 36)
    chant(s, ESC + 12, 'kay_so')
    f.claps(ESC + 8, OUT)
    fills(s, f.k, (28, 32))
    hat_roll(s, f.k, 115)
    drums(s, f.k, 37, 2, '................', '....x.......x...', 'x.x.x.x.x.x.x.x.')
    chop_at(37, 0, 0.8)
    f.finish()
    return s, dict(FIRE, levels=dict(FIRE['levels'], amb=-29.0))


CITIES = ["L.A.", "San Diego", "San Jose", "San Francisco", "Seattle", "Portland", "Vegas", "Phoenix", "Denver", "El Paso",
          "San Antonio", "Austin", "Houston", "Dallas", "Fort Worth", "O.K.C.",                  # the groove: the West
          "Minneapolis", "Chicago", "New Orleans", "Memphis", "Nashville", "Indy", "Detroit", "Columbus", "Atlanta",
          "Jacksonville", "Miami", "Charlotte", "D.C.", "Baltimore", "Philly", "Boston"]       # the escalation: the East


def city(s, beat, i, big=False):
    """One city on one beat, west to east as the plane flies: her, with the crowd shouting it along"""
    name = CITIES[i]
    hid = next(k for k, e in T.ix.items() if k.startswith('her_x12_round3.') and e['text'] == name + '!')

    def snug(y):
        return h.fit(y, 0.6) if len(y) / SR > 0.6 else y
    her(s, beat, snug(T.clip(hid, 0.02, 0.08)), 1.05, verb=0.06, dbl=0.3)
    takes = lambda: [snug(y) for y in [T.clip(hid, 0.02, 0.08)] + T.crew(slug(name), ('crew_a',))]
    y, lead = s._memo(('city', i, big), lambda: h.crowd(takes(), n=10 if big else 6, seed=i, late=0.02, far=0.5, room=0.3))
    s.vocal(beat, (y, lead), 0.75 if big else 0.55, 0.0, 0.05, processed=True)


# ================================================================== 5 · Final Approach: the one the others are built on, E-flat major
def final_approach():
    s = song(0.05)
    f = Fire(s, [('Eb1', ['Eb4', 'G4', 'Bb4']), ('C2', ['Eb4', 'G4', 'C5']), ('Ab1', ['Eb4', 'Ab4', 'C5']), ('Bb1', ['D4', 'F4', 'Bb4'])])

    def riff(bar0, bars, g=0.85):
        line = [(0, 'Eb5', .5), (0.75, 'Eb5', .25), (1.5, 'G5', .5), (2.5, 'Bb5', 1.0), (4, 'Ab5', .5), (4.75, 'G5', .25),
                (5.5, 'F5', .5), (6.5, 'Eb5', 1.0)]
        for bar in range(bar0, bar0 + bars, 2):
            for b, n, d in line:
                m = N(n)
                horn(s, bar * 4 + b, [m - 7, m - 3 if n[0] in 'GC' else m - 4, m], d, g, bright=1.15)

    def hook(at):
        sents = [T.sentence('her_x08_final_approach.0', i) for i in range(4)]
        for b, y in zip((0, 4, 12, 20), sents):
            her(s, at + b, y, 1.0, verb=0.15, dbl=0.45)
        for b in (2, 10, 24):
            crew(s, at + b, 'hot', ALL, 1.1)
        chant(s, at + 17, 'hot_as_fuck', gain=1.05)

    # build 1: the captain, the horns rising, timpani, HOT stuttering, "Coming in-", HOT
    tag(s, 0.0)
    her(s, 4.5, T.clip('design_captain_0.we_ve_begun_our_final_approach'), 0.85, verb=0.2)
    for bar in (2, 3, 4):
        f.swell(bar, 3.0, 0.45 + 0.15 * bar / 4)
    crew(s, 8, 'final_approach', ('crew_a',))
    crew(s, 12, 'final_approach', ('crew_a',))
    f.roll(12, 7)
    stutter(s, 16, 'hot')
    her(s, 18, T.clip('her_08_final_approach.1'), 1.0, verb=0.2)
    f.build(3, lambda b: crew(s, b, 'hot', ALL, 1.2))
    # drop 1 and groove
    f.drums(5, 12)
    f.eightoeight(5, 12)
    riff(5, 12)
    f.bed(5, 12)
    f.stabs(13, 4)
    hook(D1)
    chant(s, 50, 'melt_it', gain=1.0)
    drop_hit(s, D1, f.root(0))
    fills(s, f.k, (8, 12, 16))
    hat_roll(s, f.k, 35)
    for i in range(16):                                  # the roll call, the West: L.A. to O.K.C., one a beat
        city(s, GR + i, i)
    # break: the choir and strings, the horns held, her in the big room
    f.bed(17, 4, choir=True, g=0.5)
    for bar in (17, 19):
        f.swell(bar, 3.5, 0.4)
    her(s, 72, T.sentence('her_x08_final_approach.0', 2), 0.95, verb=0.45, dly=0.25)
    her(s, 78, T.sentence('her_x08_final_approach.0', 3), 0.95, verb=0.45, dly=0.25)
    # build 2: brace for impact, timpani, HOT stuttering, the gap, HOT
    chant(s, 84, 'brace_for_impact', gain=1.1)
    chant(s, 88, 'brace_for_impact', gain=1.15)
    f.roll(84, 15)
    horn(s, 88, f.chord(3), 6.0, 0.7, bright=1.0)
    stutter(s, 94, 'hot')
    her(s, 97.5, T.clip('her_08_final_approach.1'), 1.0, verb=0.2)
    f.build(23, lambda b: crew(s, b, 'hot', ALL, 1.25))
    # drop 2: everything, the choir under it; the escalation in double time
    f.drums(25, 8)
    f.drums(33, 4, double=True)
    f.eightoeight(25, 12)
    riff(25, 12, 0.9)
    f.stabs(25, 12, 0.5)
    f.bed(25, 12, choir=True)
    hook(D2)
    drop_hit(s, D2, f.root(0))
    drop_hit(s, ESC, f.root(0), impact=False)
    for i in range(16):                                  # the roll call, the East: Minneapolis to Boston
        city(s, ESC + i, 16 + i, big=True)
    f.claps(ESC + 8, OUT)
    fills(s, f.k, (28, 32))
    hat_roll(s, f.k, 115)
    # outro: the riff and claps, no kick
    drums(s, f.k, 37, 2, '................', '....x.......x...', 'x.x.x.x.x.x.x.x.', clap='....x.......x...')
    riff(37, 2, 0.75)
    her(s, OUT, T.sentence('her_x08_final_approach.0', 3), 1.0, verb=0.2, dbl=0.45)   # and New York: the landing
    fans(s, OUT + 5, lambda: T.crew('new_york', ('crew_a',)), 1.0, 'newyork', 0)
    f.finish()
    return s, FIRE


SONGS = {1: ('01 Wheels Up', wheels_up), 2: ('02 Lifted', lifted), 3: ('03 Queso', queso), 4: ('04 Red Eye Lit', red_eye_lit),
         5: ('05 Final Approach', final_approach)}

CLEAN = {3: ('03 Queso (clean)', lambda: queso(clean=True))}   # the TikTok and radio edit

if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for a in sys.argv[2:] or [str(n) for n in SONGS]:
        name, fn = CLEAN[int(a[:-1])] if a.endswith('c') else SONGS[int(a)]
        gb.RNG = np.random.default_rng(11)
        CUES.clear()
        t = time.time()
        s, cfg = fn()
        y = s.finish(studio.merge(HIPHOP, cfg))
        gb.write(os.path.join(out, name + '.wav'), y)
        if CUES:                                   # the music video's timeline, in seconds
            json.dump(dict(bpm=BPM, beat=s.beat, duration=y.shape[1] / SR, cues=sorted(CUES, key=lambda c: c['t'])),
                      open(os.path.join(out, name + '.cues.json'), 'w'), indent=1, ensure_ascii=False)
        print(f'{name}: {int(y.shape[1] / SR // 60)}:{y.shape[1] / SR % 60:04.1f}, rendered in {time.time() - t:.0f} s', flush=True)

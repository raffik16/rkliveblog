"""Red Eye: the five songs. Explicit; the clean lines stay in ../vocals.json for radio edits.

usage: python3 -I songs.py <out dir> [track numbers...]

All five at Final Approach's 98 BPM and built on its sound: a layered stadium kit, a sliding 808, timpani
rolls into the drops, horn stabs, strings, a choir under the second drop, stadium claps at the end. Each keeps
its own signature on top (the whine lead and talkbox, the piano stabs and LIFTED!, the beat switch, the chipmunk
chop, the horn riff). Every song runs on the same tight 40-bar map, about 1:41:

  bar 0       the producer tag                  bars 21-24  build 2
  bars 1-4    build 1                           bars 25-32  drop 2: the hook, everything in
  bars 5-12   drop 1: the hook                  bars 33-36  the escalation: chants, offbeat horns, claps
  bars 13-16  groove: the signature and ad-libs bars 37-38  outro
  bars 17-20  break: drums out, the down        bar 39      the sign-off: "Say cheese, motherfuckers!", "KAY-SO!"
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import hiphop as h  # noqa: E402
from hiphop import N, SR, gb, studio  # noqa: E402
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


def song(swing=0.05):
    s = h.Teaser(BPM, BARS, swing)
    for name, bar in MAP:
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

    def finish(self, bar=39, extra=None):
        s = self.s
        b = bar * 4

        def hit(b):
            horn(s, b, self.chord(0), 3.0, 1.1, bright=1.2)
            s.add('music', b, s._memo(('choir', 'end'), lambda: h.choir([m - 12 for m in self.chord(0)], 4 * s.beat)), 0.6)
            sub(s, b, self.root(0), 3)
            if extra:
                extra(b)
        ending(s, self.k, bar, chord_fn=hit)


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
    vlift = s._memo('vlift', lambda: h.vocoder(T.crew('lifted', ('crew_a',))[0],
                                                 sum(gb.voice('saw', m, 1.2, 2, 0.006) for m in (N('C4'), N('Eb4'), N('G4')))))

    def up_build(b0):
        beats = [b0 + j for j in range(8)] + [b0 + 8 + j * 0.5 for j in range(8)] + [b0 + 12 + j * 0.25 for j in range(8)]
        for j, b in enumerate(beats):
            s.vocal(b, ups, 0.55 + 0.45 * j / len(beats), processed=True)

    def hook(at, big=False):
        lines = [(0, T.clip('her_03_altitude.0')), (4, T.clip('her_03_altitude.1')), (8, T.sentence('her_x03_altitude.0', 0)),
                 (16, T.sentence('her_x03_altitude.0', 1)), (24, T.clip('her_x03_altitude.1')), (28, T.clip('her_03_altitude.4'))]
        for b, y in lines:
            her(s, at + b, y, 1.0, verb=0.15, dbl=0.4)
        for b in (2, 6, 14, 26, 30):
            chant(s, at + b, 'lifted', lift)
            if big:
                s.add('lead', at + b, vlift, 0.6)
        crew(s, at + 22, 'too_fucking_high', ('crew_b',), 1.05)

    tag(s, 0.0)
    up_build(B1)
    f.roll(12, 6)
    her(s, 18, T.clip('her_x03_altitude.1'), 1.0, verb=0.2)
    f.build(3, lambda b: chant(s, b, 'lifted', lift, 1.15))
    f.drums(5, 12)
    f.eightoeight(5, 12)
    hook(D1)
    drop_hit(s, D1, f.root(0))
    fills(s, f.k, (8, 12, 16))
    hat_roll(s, f.k, 35)
    # groove: the vocoder sings LIFTED, the crew pushes
    for b in (54, 62):
        s.add('lead', b, vlift, 0.55)
    crew(s, 58, 'louder', ('crew_a',))
    chant(s, 66.5, 'kay_so')
    # break: the chords held, strings, her laughing at the altitude
    f.bed(17, 4, g=0.45)
    her(s, 74, T.clip('her_x03_altitude.2', 0.02, 0.4), 0.9, verb=0.4, dly=0.45)
    # build 2
    up_build(B2)
    f.roll(88, 10)
    her(s, 98, T.clip('her_03_altitude.3'), 1.0, verb=0.2)
    f.build(23, lambda b: chant(s, b, 'lifted', lift, 1.2))
    # drop 2 and the escalation
    f.drums(25, 8)
    f.drums(33, 4, double=True)
    f.eightoeight(25, 12)
    f.bed(25, 12, choir=True)
    hook(D2, big=True)
    drop_hit(s, D2, f.root(0))
    drop_hit(s, ESC, f.root(0), impact=False)
    f.stabs(33, 4)
    for b in (ESC + 2, ESC + 6, ESC + 10, ESC + 14):
        chant(s, b, 'lifted', lift, 1.15)
        s.add('lead', b, vlift, 0.6)
    crew(s, ESC + 12, 'thirty_thousand', ('crew_b',))
    f.claps(ESC + 8, OUT)
    fills(s, f.k, (28, 32))
    hat_roll(s, f.k, 115)
    drums(s, f.k, 37, 2, '................', '....x.......x...', 'x.x.x.x.x.x.x.x.')
    f.finish(extra=lambda b: pno(s, b, N('C3'), 4, 0.9))
    return s, dict(FIRE, levels=dict(FIRE['levels'], music=-20.0))


# ================================================================== 3 · Turb: West on fire, the masks drop, East on fire
def turb():
    s = song(0.08)
    f = Fire(s, [('D2', ['D4', 'F4', 'A4']), ('Bb1', ['D4', 'F4', 'Bb4']), ('G1', ['D4', 'G4', 'Bb4']), ('A1', ['C#4', 'E4', 'A4'])])
    kb = h.kit('boombap')
    s.add('amb', 0, h.cabin(D2 * s.beat), 0.6)
    s.add('amb', D2, gb.crackle(int((BARS * 4 - D2 + 8) * s.beat * SR)), 1.0)
    prog = [[N('D3'), N('F3'), N('A3'), N('C4')], [N('Bb2'), N('D3'), N('F3'), N('A3')], [N('G2'), N('Bb2'), N('D3'), N('F3')],
            [N('A2'), N('C#3'), N('E3'), N('G3')]]
    for bar in range(0, 25):                                   # the West half: Rhodes
        keys(s, bar * 4, prog[bar % 4], 1.5, 0.55)
        keys(s, bar * 4 + 2.5, prog[bar % 4], 1.0, 0.4)
    riff = [(0, 'D5', .5), (0.5, 'A4', .5), (1, 'F4', 1), (2, 'E4', .5), (2.5, 'F4', .5), (3, 'A4', 1)]
    for bar in range(25, 39):                                  # the East half: the piano figure
        for b, n, d in riff:
            pno(s, bar * 4 + b, N(n), d, 0.6, oct_=False)
    lead = [(22.5, 'A5', .5), (23, 'C6', .5), (23.5, 'D6', 1.5), (30.5, 'F6', .5), (31, 'E6', .5), (31.5, 'D6', 1.0)]
    solo = [(52.5, 'D6', .5), (53, 'F6', .5), (53.5, 'E6', 1), (55, 'D6', 1), (60.5, 'A5', .5), (61, 'C6', .5), (61.5, 'D6', .5),
            (62, 'F6', 1.5), (64.5, 'E6', .5), (65, 'D6', .5), (65.5, 'C6', 1), (66.5, 'A5', 1)]
    glide(s, lead + shift_notes(lead, 8) + solo, 0.7, cutoff=3600)

    def hook(at):
        for i, b in enumerate((0, 8, 16, 24)):
            her(s, at + b, T.sentence('her_x05_turbulence.0', i), 1.0, verb=0.12, dbl=0.4)

    tag(s, 0.0)
    s.add('fx', 8, h.alarm(11, s.beat), 0.5)
    for bar in (1, 2, 3):
        her(s, bar * 4, T.clip(f'her_05_turbulence.{bar}'), 1.0, verb=0.25, dly=0.2)
    f.roll(12, 7)
    f.build(3, lambda b: crew(s, b, 'hold_the_fuck_on', ('crew_a',), 1.15))
    # drop 1 and groove: the West bounce, on the stadium kit, the 808 under it
    f.drums(5, 12)
    f.eightoeight(5, 12)
    hook(D1)
    crew(s, 26, 'shake', ('crew_a',))
    crew(s, 42, 'shake', ('crew_a',))
    crew(s, 50.5, 'whoa', ('crew_b',))
    drop_hit(s, D1, f.root(0))
    fills(s, f.k, (8, 12, 16))
    hat_roll(s, f.k, 35)
    crew(s, 58, 'hold_on', ('crew_a',))
    chant(s, 66.5, 'kay_so')
    # break: the chime, the captain, her
    s.add('fx', BR, h.chime(), 0.6)
    her(s, BR + 2, T.clip('design_captain_0.seatbelts_on_everyone_it_s_going_to_be_a'), 0.9, verb=0.25)
    her(s, 80, T.clip('her_x05_turbulence.1', 0.02, 0.4), 0.85, verb=0.35, dly=0.35)
    # build 2: brace, timpani, then the masks drop and the tape stops
    f.drums(21, 3)
    s.add('fx', B2, h.alarm(13, s.beat), 0.5)
    for b in (84, 88, 92):
        her(s, b, T.clip('her_05_turbulence.1'), 1.0, verb=0.25, dly=0.2)
    f.roll(88, 10)
    drums(s, f.k, 24, 1, 'x.....x.........', '....x...........', 'x.x.x.x.........')
    s.tape_stop(98, 2)
    crew(s, 99, 'masks_down', ('crew_b',), 1.2)
    # drop 2: East Coast, hard: boom bap snare over the stadium kick, the 808, horns and choir
    f.drums(25, 8)
    f.drums(33, 4, double=True)
    s.kit(25, 12, [(kb['snare'], '....x.......x...', 0.55, -0.1, None)])
    f.eightoeight(25, 12)
    f.bed(25, 12, choir=True)
    hook(D2)
    for b in (106, 122):
        crew(s, b, 'shake', ('crew_a',))
    drop_hit(s, D2, f.root(0))
    drop_hit(s, ESC, f.root(0), impact=False)
    f.stabs(33, 4)
    chant(s, ESC, 'oh_shit', gain=1.1)
    crew(s, ESC + 6, 'hold_the_fuck_on', ('crew_a',), 1.1)
    chant(s, ESC + 12, 'kay_so')
    f.claps(ESC + 8, OUT)
    fills(s, f.k, (28, 32))
    hat_roll(s, f.k, 115)
    drums(s, kb, 37, 2, '................', '....x.......x...', 'x.x.x.x.x.x.x.x.')
    f.finish(extra=lambda b: pno(s, b, N('D3'), 4, 0.9))
    return s, dict(FIRE, levels=dict(FIRE['levels'], amb=-30.0))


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
    chant(s, ESC + 12, 'kay_so')
    f.claps(ESC + 8, OUT)
    fills(s, f.k, (28, 32))
    hat_roll(s, f.k, 115)
    drums(s, f.k, 37, 2, '................', '....x.......x...', 'x.x.x.x.x.x.x.x.')
    chop_at(37, 0, 0.8)
    f.finish()
    return s, dict(FIRE, levels=dict(FIRE['levels'], amb=-29.0))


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
    crew(s, 56, 'extra_cheese', ('crew_b',))
    chant(s, 60, 'hot_as_fuck')
    stutter(s, 63, 'hot')
    chant(s, 66.5, 'kay_so')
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
    crew(s, ESC + 2, 'hot', ALL, 1.15)
    chant(s, ESC + 6, 'hot_as_fuck', gain=1.1)
    stutter(s, ESC + 10, 'hot')
    chant(s, ESC + 12, 'kay_so')
    f.claps(ESC + 8, OUT)
    fills(s, f.k, (28, 32))
    hat_roll(s, f.k, 115)
    # outro: the riff and claps, no kick
    drums(s, f.k, 37, 2, '................', '....x.......x...', 'x.x.x.x.x.x.x.x.', clap='....x.......x...')
    riff(37, 2, 0.75)
    f.finish()
    return s, FIRE


SONGS = {1: ('01 Wheels Up', wheels_up), 2: ('02 Lifted', lifted), 3: ('03 Turb', turb), 4: ('04 Red Eye Lit', red_eye_lit),
         5: ('05 Final Approach', final_approach)}

if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for n in [int(a) for a in sys.argv[2:]] or list(SONGS):
        name, fn = SONGS[n]
        gb.RNG = np.random.default_rng(11)
        t = time.time()
        s, cfg = fn()
        y = s.finish(studio.merge(HIPHOP, cfg))
        gb.write(os.path.join(out, name + '.wav'), y)
        print(f'{name}: {int(y.shape[1] / SR // 60)}:{y.shape[1] / SR % 60:04.1f}, rendered in {time.time() - t:.0f} s', flush=True)

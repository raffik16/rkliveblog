"""Red Eye: the five songs, built in full. Explicit; the clean lines stay in ../vocals.json for radio edits.

usage: python3 -I songs.py <out dir> [track numbers...]

Every song runs on the same 54-bar map, so the album hangs together:
  bar 0       the producer tag            bars 29-32  build 2
  bars 1-4    build 1                     bars 33-48  drop 2: the hook twice, a new layer or a beat switch
  bars 5-12   drop 1: the hook            bars 49-52  outro
  bars 13-20  groove: the instrument and the ad-libs
  bars 21-28  break: drums out            bar 53      the sign-off: "Say cheese, motherfuckers!", then "KAY-SO!"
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

BARS = 54
MAP = [('Tag', 0), ('Build', 1), ('Drop', 5), ('Groove', 13), ('Break', 21), ('Build 2', 29), ('Drop 2', 33),
       ('Outro', 49), ('Sign-off', 53)]


def song(bpm, swing):
    s = h.Teaser(bpm, BARS, swing)
    for name, bar in MAP:
        s.section(name, bar)
    return s


def chant(s, beat, line, her_ids=(), gain=1.1):
    """A crowd shout: every crew take of the line, plus hers if she has it"""
    def make():
        clips = T.crew(line) + [T.clip(i, 0.02, 0.1) for i in her_ids]
        return h.stack(clips)
    y, lead = s._memo(('chant', line, tuple(her_ids)), make)
    s.vocal(beat, (y, lead), gain, 0.0, 0.08, 0.0, processed=True)


def glide(s, notes, gain=0.8, cutoff=3800, vib=0.3):
    s.add('lead', 0, studio.glide_line([(b, N(n), d) for b, n, d in notes], s.beat, s.n, glide=0.09, vib=vib, vib_hz=5.8,
                                        voices=((0, 0, 0.0), (1, 5, 0.0)), cutoff=cutoff, drive=1.4), gain)


def shift_notes(notes, by):
    return [(b + by, n, d) for b, n, d in notes]


# ================================================================== 1 · Wheels Up: G-funk, 94 BPM, E-flat minor
def wheels_up():
    s = song(94, 0.12)
    k = h.kit('gfunk')
    Ebm9, Abm9 = [N(n) for n in ('Eb3', 'Gb3', 'Bb3', 'Db4', 'F4')], [N(n) for n in ('Ab3', 'B3', 'Eb4', 'Gb4', 'Bb4')]
    for bar in range(0, 53):
        c = Ebm9 if bar % 2 == 0 else Abm9
        g = 0.85 if 21 <= bar < 29 else 0.7
        keys(s, bar * 4, c, 1.5, g)
        keys(s, bar * 4 + 2.5, c, 1.0, g * 0.7)
    phrase = [(0, 'Eb2', .75), (1, 'Eb2', .25), (1.5, 'Gb2', .5), (2.5, 'Bb1', .5), (3, 'Db2', .5), (3.5, 'Eb2', .5),
              (4, 'Ab1', .75), (5, 'Ab1', .25), (5.5, 'B1', .5), (6.5, 'Eb2', .5), (7, 'Gb2', .25), (7.25, 'F2', .25), (7.5, 'Db2', .5)]
    for bar in list(range(1, 21, 2)) + list(range(29, 49, 2)):
        prev = None
        for b, n, d in phrase:
            s.bass(bar * 4 + b, N(n), d * s.beat, kind='tri', cutoff=(900, 300), res=0.2, drive=1.3, sub=0.9,
                   glide_from=prev if d <= .25 else None)
            prev = N(n)
    for bar in list(range(21, 29)) + list(range(49, 53)):
        s.bass(bar * 4, N('Eb2') if bar % 2 == 0 else N('Ab1'), 3.0 * s.beat, kind='sine', cutoff=(600, 300), drive=1.1, sub=1.0)
    s.sweeps += [('music', 0, 18, 500, 9000, 'lp'), ('bass', 0, 18, 300, 6000, 'lp'),
                 ('music', 84, 100, 9000, 1400, 'lp'), ('music', 100, 130, 1400, 9000, 'lp')]
    lead = [(22.5, 'Bb5', .5), (23, 'Db6', .5), (23.5, 'Eb6', 1.5), (30.5, 'Db6', .5), (31, 'Bb5', .5), (31.5, 'Ab5', .5),
            (32, 'Bb5', 1.5), (38.5, 'Bb5', .5), (39, 'Db6', .5), (39.5, 'F6', .5), (40, 'Eb6', 2.0)]
    solo = [(52.5, 'Bb5', .5), (53, 'Db6', .5), (53.5, 'Eb6', 1), (54.5, 'F6', .5), (55, 'Eb6', .5), (55.5, 'Db6', 1.5),
            (60.5, 'Bb5', .5), (61, 'Db6', .5), (61.5, 'Eb6', .5), (62, 'Gb6', 1), (63, 'F6', .5), (63.5, 'Eb6', 1.5),
            (68.5, 'Db6', .5), (69, 'Eb6', .5), (69.5, 'Bb5', 1.5), (71, 'Ab5', .5), (71.5, 'Bb5', 2),
            (76.5, 'Eb6', .5), (77, 'F6', .5), (77.5, 'Gb6', .5), (78, 'F6', .5), (78.5, 'Eb6', .5), (79, 'Db6', .5), (79.5, 'Eb6', 3)]
    glide(s, lead + solo + shift_notes(lead, 112) + shift_notes(lead, 144))
    tb = s._memo('tb', lambda: h.talkbox(T, 'her_01_wheels_up.2', [N(n) for n in ('Bb4', 'Db5', 'Bb4', 'Eb5', 'Db5', 'Bb4', 'Ab4', 'Ab4', 'Bb4')], s.beat))
    e = T.ix['her_01_wheels_up.2']
    w = e['words']
    piece = lambda a, b: tb[int((w[a]['t0'] - e['t0']) * SR):int((w[b]['t1'] - e['t0'] + 0.35) * SR)].copy()
    wheels_up_tb, catch_tb = piece(0, 1), piece(4, 8)

    def hook(at):
        for i, b in enumerate((0, 8)):
            her(s, at + b, h.sung(T.sentence('her_01_wheels_up.1', i), 3, 'minor', 0.7), 1.0, verb=0.15, dbl=0.45)
        for i, b in enumerate((16, 24)):
            her(s, at + b, h.sung(T.sentence('her_x01_wheels_up.1', i), 3, 'minor', 0.7), 1.0, verb=0.15, dbl=0.45)
        for b in (6, 14):
            s.add('lead', at + b, wheels_up_tb, 0.95)
        crew(s, at + 12.5, 'red_eye', ('crew_b',))
        crew(s, at + 21.5, 'top_down', ('crew_b',))
        crew(s, at + 29.5, 'wheels_the_fuck_up', ('crew_a',), 1.1)

    # intro and build 1: the captain, a countdown, the roll, half a bar of nothing, WHEELS UP
    tag(s, 0.0)
    her(s, 4.5, T.clip('design_captain_0.flight_attendants_prepare_for_takeoff'), 0.85, verb=0.2)
    s.kit(1, 4, [(k['hat'], 'x.x.x.x.x.x.x.x.', 0.35, 0.25, None, 'tops'), (k['shaker'], 'xxxxxxxxxxxxxxxx', 0.2, -0.3, None, 'tops')])
    for b, line in ((8, 'three'), (12, 'two'), (16, 'one')):
        crew(s, b, line, ('crew_a',))
    s.build(3, 2, k['snare'], gap=1.0, hp=700, buses=('drums', 'tops', 'sub', 'bass', 'music', 'fx', 'lead'))
    crew(s, 19, 'wheels_up', ('crew_a',), 1.1)
    # drop 1
    beat = dict(kick='x.....x...x.....', snare='....x.......x...', hats='x.x.x.x.x.x.x.x.', clap='....x.......x...',
                ohat='..............x.', shaker='o.o.o.o.o.o.o.o.')
    drums(s, k, 5, 16, **beat)
    hook(20)
    drop_hit(s, 20, N('Eb1'))
    # groove: the whine lead takes the front, the crew in the gaps
    her(s, 58, T.clip('her_01_wheels_up.3'), 0.95, verb=0.2)
    crew(s, 66, 'lift_off', ('crew_a',))
    crew(s, 74, 'top_down', ('crew_b',))
    chant(s, 82.5, 'kay_so')
    fills(s, k, (8, 12, 16, 20))
    # break: just hats, the talkbox sings the whole line, her in the dark
    s.kit(21, 8, [(k['hat'], 'x.x.x.x.x.x.x.x.', 0.28, 0.25, None, 'tops'), (k['shaker'], 'o.o.o.o.o.o.o.o.', 0.2, -0.3, None, 'tops')])
    s.add('lead', 84, tb, 0.95)
    her(s, 96, T.clip('her_01_wheels_up.4', 0.02, 0.4), 0.85, verb=0.4, dly=0.45)
    her(s, 106, T.clip('her_x01_wheels_up.2'), 0.9, verb=0.25, dly=0.3)
    # build 2: the countdown again, and lift off
    drums(s, k, 29, 2, 'x.......x.......', '....x.......x...', 'x.x.x.x.x.x.x.x.')
    for b, line in ((120, 'three'), (124, 'two'), (128, 'one')):
        crew(s, b, line, ('crew_a',))
    chant(s, 126.5, 'fuck_it', gain=0.9)
    s.build(31, 2, k['snare'], gap=1.0, hp=700, buses=('drums', 'tops', 'sub', 'bass', 'music', 'fx', 'lead'))
    crew(s, 131, 'lift_off', ('crew_a',), 1.15)
    # drop 2: the hook twice, the second time with a doubled clap and the talkbox louder
    drums(s, k, 33, 16, **beat)
    s.kit(41, 8, [(k['clap'], '....x.......x...', 0.45, -0.3, None), (k['ohat'], '......x.......x.', 0.3, 0.3, None, 'tops')])
    hook(132)
    hook(164)
    drop_hit(s, 132, N('Eb1'))
    drop_hit(s, 164, N('Eb1'), impact=False)
    fills(s, k, (36, 40, 44, 48))
    chant(s, 194, 'kay_so')
    # outro: no kick, the talkbox catches the air
    drums(s, k, 49, 4, '................', '....x.......x...', 'x.x.x.x.x.x.x.x.')
    s.add('lead', 200, catch_tb, 0.9)
    ending(s, k, 53, chord_fn=lambda b: (keys(s, b, Ebm9, 4, 0.8), sub(s, b, N('Eb1'), 3)))
    return s, dict(levels=dict(lead=-22.0))


# ================================================================== 2 · Lifted: stadium anthem, 100 BPM, C minor
def lifted():
    s = song(100, 0.06)
    k = h.kit('stadium')
    prog = [['C3', 'G3', 'C4', 'Eb4', 'G4'], ['Ab2', 'Eb3', 'Ab3', 'C4', 'Eb4'], ['Eb3', 'Bb3', 'Eb4', 'G4', 'Bb4'],
            ['Bb2', 'F3', 'Bb3', 'D4', 'F4']]
    roots = ['C2', 'Ab1', 'Eb2', 'Bb1']
    for bar in range(0, 53):
        notes = [N(n) for n in prog[bar % 4]]
        if 21 <= bar < 29:                                     # the break: the chord held, strings under it
            y = s._memo(('held', bar % 4), lambda notes=notes: sum(h.piano(m, 3.5 * s.beat, 0.7) for m in notes) / 3)
            s.add('music', bar * 4, y, 0.8)
            s.add('mrev', bar * 4, y, 0.4)
            strings(s, bar * 4, notes[1:4], 4, 0.4)
            continue
        for b in (0, 1.5, 3):
            y = s._memo(('stab', bar % 4), lambda notes=notes: sum(h.piano(m, 0.35 * s.beat, 0.9) for m in notes) / 3)
            s.add('music', bar * 4 + b, y, 0.8)
            s.add('mrev', bar * 4 + b, y, 0.3)
        if 5 <= bar < 21 or 33 <= bar < 49:
            sub(s, bar * 4, N(roots[bar % 4]), 3.5)
    s.sweeps += [('music', 0, 18, 400, 10000, 'lp'), ('music', 116, 130, 1200, 10000, 'lp')]
    ups = s._memo('ups', lambda: h.stack([up_chop('crew_a', i) for i in range(3)], octave=0.25))

    def up_build(b0):
        beats = [b0 + j for j in range(8)] + [b0 + 8 + j * 0.5 for j in range(8)] + [b0 + 12 + j * 0.25 for j in range(8)]
        for j, b in enumerate(beats):
            s.vocal(b, ups, 0.55 + 0.45 * j / len(beats), processed=True)

    lift = ('her_x10_round2.0', 'her_x10_round2.1')
    vlift = s._memo('vlift', lambda: h.vocoder(T.crew('lifted', ('crew_a',))[0],
                                                 sum(gb.voice('saw', m, 1.2, 2, 0.006) for m in (N('C4'), N('Eb4'), N('G4')))))
    clap = studio.clap(5, tail=0.26, f=1100, body=0.3)

    def claps(b0, b1, step=2.0):
        b = b0 + 1
        while b < b1:
            for d, g in ((0, 0.7), (0.012, 0.5), (0.021, 0.45)):
                s.add('drums', None, clap, g, pan=(d * 30 - 0.3), sec=s.time(b) + d)
            s.add('mrev', b, clap, 0.35)
            b += step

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
    up_build(4)
    her(s, 18, T.clip('her_x03_altitude.1'), 1.0, verb=0.2)
    s.build(3, 2, k['snare'], gap=1.0, hp=900)
    chant(s, 19, 'lifted', lift, 1.15)
    beat = dict(kick='x.....x.x.......', snare='....x.......x...', hats='x.x.x.x.x.x.x.x.', ohat='..x...x...x...x.')
    drums(s, k, 5, 16, **beat)
    claps(20, 84)
    hook(20)
    drop_hit(s, 20, N('C2'))
    # groove
    for b in (54, 62, 70, 78):
        s.add('lead', b, vlift, 0.55)
    crew(s, 58, 'louder', ('crew_a',))
    crew(s, 66, 'higher', ('crew_a',))
    for b in (72, 73, 74, 75):
        s.vocal(b, ups, 0.8, processed=True)
    her(s, 79, T.clip('her_03_altitude.5'), 0.9, verb=0.25)
    chant(s, 82.5, 'kay_so')
    fills(s, k, (8, 12, 16, 20))
    for b in (35, 43, 67, 83):
        hat_roll(s, k, b)
    # break: the chords held, her laughing at the altitude
    her(s, 92, T.clip('her_x03_altitude.2', 0.02, 0.4), 0.9, verb=0.4, dly=0.45)
    crew(s, 104, 'thirty_thousand', ('crew_b',), 0.8)
    # build 2
    up_build(116)
    her(s, 130, T.clip('her_03_altitude.3'), 1.0, verb=0.2)
    s.build(31, 2, k['snare'], gap=1.0, hp=900)
    chant(s, 131, 'lifted', lift, 1.15)
    # drop 2: the hook twice, the second time the vocoder sings the chant too and the claps double
    drums(s, k, 33, 16, **beat)
    claps(132, 196)
    claps(164.5, 196, 1.0)
    hook(132)
    hook(164, big=True)
    drop_hit(s, 132, N('C2'))
    drop_hit(s, 164, N('C2'), impact=False)
    fills(s, k, (36, 40, 44, 48))
    for b in (147, 163, 179, 195):
        hat_roll(s, k, b)
    # outro
    drums(s, k, 49, 4, '................', '....x.......x...', 'x.x.x.x.x.x.x.x.')
    claps(196, 212)
    crew(s, 204, 'thirty_thousand', ('crew_b',))
    ending(s, k, 53, chord_fn=lambda b: (pno(s, b, N('C3'), 4, 0.9), sub(s, b, N('C2'), 3)))
    return s, dict(levels=dict(music=-20.0))


# ================================================================== 3 · Turb: West bounce, the masks drop, East boom bap
def turb():
    s = song(96, 0.12)
    kg, kb = h.kit('gfunk'), h.kit('boombap')
    s.add('amb', 0, h.cabin(132 * s.beat), 0.6)
    s.add('amb', 132, gb.crackle(int(80 * s.beat * SR)), 1.0)
    prog = [('D', [N('D3'), N('F3'), N('A3'), N('C4')]), ('Bb', [N('Bb2'), N('D3'), N('F3'), N('A3')]),
            ('G', [N('G2'), N('Bb2'), N('D3'), N('F3')]), ('A', [N('A2'), N('C#3'), N('E3'), N('G3')])]
    for bar in range(0, 33):                                   # the West half: Rhodes, the bouncing bass
        r, c = prog[bar % 4]
        keys(s, bar * 4, c, 1.5, 0.55)
        keys(s, bar * 4 + 2.5, c, 1.0, 0.4)
        if 5 <= bar < 21 or 29 <= bar < 32:
            for b, dn, d in ((0, 0, .75), (1.5, 0, .5), (2.5, 7, .5), (3.25, 12, .25), (3.5, 10, .5)):
                s.bass(bar * 4 + b, N(r + '2') + dn - (12 if r in ('Bb', 'G', 'A') else 0), d * s.beat, kind='tri',
                       cutoff=(900, 300), drive=1.4, sub=0.9)
    riff = [(0, 'D5', .5), (0.5, 'A4', .5), (1, 'F4', 1), (2, 'E4', .5), (2.5, 'F4', .5), (3, 'A4', 1)]
    for bar in range(33, 53):                                  # the East half: the piano figure, dusty drums
        for b, n, d in riff:
            pno(s, bar * 4 + b, N(n), d, 0.6, oct_=False)
        if bar < 49:
            sub(s, bar * 4, N('D2'), 1.5)
            sub(s, bar * 4 + 2.5, N('D2') if bar % 2 else N('A1'), 1.0)
    lead = [(22.5, 'A5', .5), (23, 'C6', .5), (23.5, 'D6', 1.5), (30.5, 'F6', .5), (31, 'E6', .5), (31.5, 'D6', 1.0)]
    solo = [(52.5, 'D6', .5), (53, 'F6', .5), (53.5, 'E6', 1), (55, 'D6', 1), (60.5, 'A5', .5), (61, 'C6', .5), (61.5, 'D6', .5),
            (62, 'F6', 1.5), (68.5, 'E6', .5), (69, 'D6', .5), (69.5, 'C6', 1), (71, 'A5', 1), (76.5, 'D6', .5), (77, 'F6', .5),
            (77.5, 'A6', 1), (78.5, 'G6', .5), (79, 'F6', .5), (79.5, 'E6', 2)]
    glide(s, lead + shift_notes(lead, 8) + solo, 0.7, cutoff=3600)

    def hook(at):
        for i, b in enumerate((0, 8, 16, 24)):
            her(s, at + b, T.sentence('her_x05_turbulence.0', i), 1.0, verb=0.12, dbl=0.4)

    tag(s, 0.0)
    s.add('fx', 8, h.alarm(11, s.beat), 0.5)
    for bar in (1, 2, 3):
        her(s, bar * 4, T.clip(f'her_05_turbulence.{bar}'), 1.0, verb=0.25, dly=0.2)
    s.build(3, 2, kg['snare'], gap=1.0, hp=900)
    crew(s, 19, 'hold_the_fuck_on', ('crew_a',), 1.1)
    # drop 1 and the groove: the West Coast bounce
    west = dict(kick='x.....x...x.....', snare='....x.......x...', hats='x.x.x.x.x.x.x.x.', clap='....x.......x...')
    drums(s, kg, 5, 16, **west)
    hook(20)
    crew(s, 26, 'shake', ('crew_a',))
    crew(s, 42, 'shake', ('crew_a',))
    crew(s, 50.5, 'whoa', ('crew_b',))
    drop_hit(s, 20, N('D2'))
    fills(s, kg, (8, 12, 16, 20))
    crew(s, 58, 'hold_on', ('crew_a',))
    chant(s, 74, 'oh_shit', gain=1.0)
    chant(s, 82.5, 'kay_so')
    # break: the cabin, the captain, her breathing
    s.add('fx', 84, h.chime(), 0.6)
    her(s, 86, T.clip('design_captain_0.seatbelts_on_everyone_it_s_going_to_be_a'), 0.9, verb=0.25)
    her(s, 100, T.clip('her_05_turbulence.4', 0.02, 0.4), 0.85, verb=0.4, dly=0.4)
    her(s, 108, T.clip('her_x05_turbulence.1', 0.02, 0.4), 0.85, verb=0.35, dly=0.35)
    # build 2: brace, then the masks drop and the tape stops
    drums(s, kg, 29, 3, **west)
    s.add('fx', 116, h.alarm(13, s.beat), 0.5)
    for b in (116, 120, 124):
        her(s, b, T.clip('her_05_turbulence.1'), 1.0, verb=0.25, dly=0.2)
    drums(s, kg, 32, 1, 'x.....x.........', '....x...........', 'x.x.x.x.........')
    s.tape_stop(130, 2)
    crew(s, 131, 'masks_down', ('crew_b',), 1.15)
    # drop 2: East Coast boom bap, the hook twice
    east = dict(kick='x.......xx......', snare='....x.......x...', hats='x.x.x.x.x.x.x.x.', ohat='.......x........')
    drums(s, kb, 33, 16, **east)
    hook(132)
    hook(164)
    for b in (138, 154, 170, 186):
        crew(s, b, 'shake', ('crew_a',))
    chant(s, 162, 'oh_shit', gain=1.05)
    drop_hit(s, 132, N('D2'))
    fills(s, kb, (36, 40, 44, 48))
    chant(s, 194, 'kay_so')
    drums(s, kb, 49, 4, '................', '....x.......x...', 'x.x.x.x.x.x.x.x.')
    ending(s, kb, 53, chord_fn=lambda b: (pno(s, b, N('D3'), 4, 0.9), sub(s, b, N('D2'), 3)))
    return s, dict(levels=dict(amb=-30.0))


# ================================================================== 4 · Red Eye Lit: chipmunk soul, 95 BPM, B-flat major
def red_eye_lit():
    s = song(95, 0.18)
    k = h.kit('boombap')
    prog = [('Bb', ['Bb3', 'D4', 'F4', 'A4']), ('G', ['G3', 'Bb3', 'D4', 'F4']), ('Eb', ['Eb3', 'G3', 'Bb3', 'D4']),
            ('F', ['F3', 'A3', 'C4', 'Eb4'])]
    for bar in range(0, 53):
        r, c = prog[bar % 4]
        keys(s, bar * 4, [N(n) for n in c], 3.0, 0.55 if 21 <= bar < 29 else 0.45)
        if 5 <= bar < 21 or 33 <= bar < 49:
            root = N(r + '1') if r in ('Bb', 'G') else N(r + '2')
            sub(s, bar * 4, root, 1.5)
            sub(s, bar * 4 + 2.5, root, 1.0)
    s.add('amb', 0, gb.crackle(int(BARS * 4 * s.beat * SR)), 1.0)
    chops = [s._memo(('chop', i), lambda i=i: h.chipmunk(h.sung(T.sentence('her_x07_red_eye.0', i), 10, 'major', 0.8)))
             for i in range(2)]
    red = s._memo('red', lambda: h.chipmunk(h.sung(T.word('her_x07_red_eye.0', 0), 10, 'major', 0.8)))
    lit = ('her_x10_round2.2',)

    def stutter(b0):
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
    stutter(8)
    horn(s, 16, [N('Bb3'), N('D4'), N('F4')], 3.0, 0.6, bright=0.7)
    s.build(3, 2, k['snare'], gap=1.0, hp=800, buses=('drums', 'tops', 'sub', 'bass', 'music', 'fx', 'lead'))
    crew(s, 19, 'still_up', ('crew_a',), 1.1)
    beat = dict(kick='x......x.x......', snare='....x.......x...', hats='x.x.x.x.x.x.x.x.', ohat='..............x.')
    # drop 1
    drums(s, k, 5, 16, **beat)
    for i, bar in enumerate((5, 7, 9)):
        chop_at(bar, i)
    horns(5, 16)
    crew(s, 26.5, 'up_all_fucking_night', ('crew_b',), 1.05)
    crew(s, 42.5, 'morning', ('crew_a',))
    her(s, 44, T.clip('her_x07_red_eye.1'), 1.0, verb=0.18, dbl=0.4)
    crew(s, 50.5, 'damn', ('crew_b',))
    drop_hit(s, 20, N('Bb1'))
    fills(s, k, (8, 12, 16, 20))
    # groove: the chop keeps going, the crew names the song
    for i, bar in enumerate((13, 15, 17, 19)):
        chop_at(bar, i, 0.9)
    crew(s, 58.5, 'up_all_fucking_night', ('crew_b',))
    her(s, 70, T.clip('her_07_red_eye.2'), 0.95, verb=0.2)
    chant(s, 62.5, 'red_eye_lit', lit)
    chant(s, 78, 'red_eye_lit', lit)
    chant(s, 82.5, 'kay_so')
    # break: the chop alone, filtered; her line in the room
    for i, bar in enumerate((21, 23, 25, 27)):
        chop_at(bar, i, 0.8)
    s.sweeps.append(('lead', 84, 116, 900, 6000, 'lp'))
    her(s, 100, T.clip('her_x07_red_eye.1', 0.02, 0.4), 0.9, verb=0.45, dly=0.3)
    # build 2
    stutter(120)
    horn(s, 128, [N('Bb3'), N('D4'), N('F4')], 3.0, 0.7, bright=0.8)
    s.build(31, 2, k['snare'], gap=1.0, hp=800, buses=('drums', 'tops', 'sub', 'bass', 'music', 'fx', 'lead'))
    crew(s, 131, 'still_up', ('crew_a',), 1.15)
    # drop 2: the chop twice through, the horns all the way, the title shouted
    drums(s, k, 33, 16, **beat)
    for i, bar in enumerate(range(33, 45, 2)):
        chop_at(bar, i)
    horns(33, 16)
    her(s, 180, T.clip('her_x07_red_eye.1'), 1.0, verb=0.18, dbl=0.45)
    for b in (138, 154, 170):
        chant(s, b, 'red_eye_lit', lit)
    crew(s, 146.5, 'up_all_fucking_night', ('crew_b',))
    crew(s, 162.5, 'morning', ('crew_a',))
    crew(s, 186.5, 'damn', ('crew_b',))
    drop_hit(s, 132, N('Bb1'))
    fills(s, k, (36, 40, 44, 48))
    chant(s, 194, 'kay_so')
    drums(s, k, 49, 4, '................', '....x.......x...', 'x.x.x.x.x.x.x.x.')
    chop_at(49, 0, 0.8)
    ending(s, k, 53, chord_fn=lambda b: (horn(s, b, [N('Bb3'), N('D4'), N('F4')], 2.0, 1.0), sub(s, b, N('Bb1'), 3)))
    return s, dict(levels=dict(lead=-20.0, amb=-29.0, sub=-17.5))


# ================================================================== 5 · Final Approach: the fire one, 98 BPM, E-flat major
def final_approach():
    """Layered stadium drums with timpani rolls, a sliding 808, a full horn section with offbeat stabs, strings,
    and a choir in the second drop. I-vi-IV-V, so it climbs."""
    s = song(98, 0.05)
    k = h.kit('stadium')
    k2 = h.kit('hard')
    prog = [('Eb', ['Eb4', 'G4', 'Bb4']), ('C', ['Eb4', 'G4', 'C5']), ('Ab', ['Eb4', 'Ab4', 'C5']), ('Bb', ['D4', 'F4', 'Bb4'])]
    roots = {'Eb': 'Eb1', 'C': 'C2', 'Ab': 'Ab1', 'Bb': 'Bb1'}
    timp = studio.tom(85, 0.45)

    def roll(b0, beats, rate=4):                         # timpani: a low tom rolling and swelling
        n = int(beats * rate)
        for j in range(n):
            s.add('drums', b0 + j / rate, timp, 0.25 + 0.6 * (j / n) ** 1.5, pan=0.1 * np.sin(j))

    def eightoeight(bar0, bars):
        notes = []
        for bar in range(bar0, bar0 + bars):
            r = N(roots[prog[bar % 4][0]])
            b = bar * 4
            notes += [(b, r, 1.5), (b + 1.5, r, 0.5), (b + 2.5, r, 0.75), (b + 3.25, r + 12, 0.25), (b + 3.5, r, 0.5)]
        s.add('sub', 0, studio.sub_line(notes, s.beat, s.n, drive=2.4, glide=0.06), 0.9)

    def riff(bar0, bars, g=0.85):
        line = [(0, 'Eb5', .5), (0.75, 'Eb5', .25), (1.5, 'G5', .5), (2.5, 'Bb5', 1.0), (4, 'Ab5', .5), (4.75, 'G5', .25),
                (5.5, 'F5', .5), (6.5, 'Eb5', 1.0)]
        for bar in range(bar0, bar0 + bars, 2):
            for b, n, d in line:
                m = N(n)
                horn(s, bar * 4 + b, [m - 7, m - 3 if n[0] in 'GC' else m - 4, m], d, g, bright=1.15)

    def stabs(bar0, bars, g=0.55):                       # the offbeat hits: every "and"
        for bar in range(bar0, bar0 + bars):
            notes = [N(n) for n in prog[bar % 4][1]]
            for j in range(4):
                horn(s, bar * 4 + j + 0.5, notes, 0.22, g, bright=1.2)

    def bed(bar0, bars, choir=False):
        for bar in range(bar0, bar0 + bars):
            notes = [N(n) for n in prog[bar % 4][1]]
            strings(s, bar * 4, [m - 12 for m in notes], 4, 0.4)
            if choir:
                s.add('music', bar * 4, s._memo(('choir', bar % 4), lambda notes=notes: h.choir([m - 12 for m in notes], 4 * s.beat)), 0.5)

    hot = s._memo('hot', lambda: h.stack(T.crew('hot')))
    hotchop = (hot[0][:, :int(0.32 * SR)].copy(), hot[1])

    def hot_stutter(b0):
        for j, b in enumerate([b0, b0 + 0.5, b0 + 1, b0 + 1.25, b0 + 1.5, b0 + 1.75]):
            s.vocal(b, hotchop, 0.6 + 0.08 * j, processed=True)

    def hook(at):
        sents = [T.sentence('her_x08_final_approach.0', i) for i in range(4)]
        for b, y in zip((0, 4, 12, 20), sents):
            her(s, at + b, y, 1.0, verb=0.15, dbl=0.45)
        for b in (2, 10, 24):
            crew(s, at + b, 'hot', ALL, 1.1)
        chant(s, at + 17, 'hot_as_fuck', gain=1.05)

    big = dict(kick='x.......x.....x.', snare='....x.......x...', hats='x.x.x.x.x.x.x.x.', clap='....x.......x...',
               ohat='..x...x...x...x.')
    double = dict(kick='x.......x.x...x.', snare='....x.......x...', hats='xxxxxxxxxxxxxxxx', clap='....x.......x...',
                  ohat='..x...x...x...x.')

    # intro and build 1: the captain, the horns rising, timpani, HOT stuttering, "Coming in-", HOT
    tag(s, 0.0)
    her(s, 4.5, T.clip('design_captain_0.we_ve_begun_our_final_approach'), 0.85, verb=0.2)
    for bar, r in ((2, 'Eb'), (3, 'Ab'), (4, 'Bb')):
        horn(s, bar * 4, [N(n) for n in dict(prog)[r] if True], 3.0, 0.45 + 0.15 * bar / 4, bright=0.6 + 0.15 * bar)
    crew(s, 8, 'final_approach', ('crew_a',))
    crew(s, 12, 'final_approach', ('crew_a',))
    roll(12, 7, 4)
    hot_stutter(16)
    her(s, 18, T.clip('her_08_final_approach.1'), 1.0, verb=0.2)
    s.build(3, 2, k['snare'], gap=1.0, hp=900, buses=('drums', 'tops', 'sub', 'bass', 'music', 'fx', 'lead'))
    crew(s, 19, 'hot', ALL, 1.2)
    # drop 1
    drums(s, k, 5, 8, **big)
    s.kit(5, 8, [(k2['snare'], '....x.......x...', 0.45, 0.15, None), (k2['rim'], '..........x....x', 0.3, -0.25, None)])
    eightoeight(5, 16)
    riff(5, 8)
    bed(5, 8)
    hook(20)
    chant(s, 50, 'melt_it', gain=1.0)
    drop_hit(s, 20, N('Eb1'))
    fills(s, k, (8, 12))
    for b in (35, 51):
        hat_roll(s, k, b, 1.0, 8)
    # groove: the offbeat horns come in, the crew trades shouts
    drums(s, k, 13, 8, **big)
    s.kit(13, 8, [(k2['snare'], '....x.......x...', 0.45, 0.15, None)])
    riff(13, 8)
    stabs(13, 8)
    bed(13, 8)
    crew(s, 58, 'melt_it', ('crew_b',))
    crew(s, 66, 'extra_cheese', ('crew_b',))
    chant(s, 74, 'hot_as_fuck')
    hot_stutter(78)
    chant(s, 82.5, 'kay_so')
    fills(s, k, (16, 20))
    for b in (67, 83):
        hat_roll(s, k, b, 1.0, 6)
    # break: the choir and strings, the horns held, her lines in the big room
    for bar in range(21, 29):
        notes = [N(n) for n in prog[bar % 4][1]]
        s.add('music', bar * 4, s._memo(('choir', bar % 4), lambda notes=notes: h.choir([m - 12 for m in notes], 4 * s.beat)), 0.65)
        strings(s, bar * 4, [m - 12 for m in notes], 4, 0.5)
        if bar % 2 == 1:
            horn(s, bar * 4, notes, 3.5, 0.4, bright=0.6)
    her(s, 92, T.sentence('her_x08_final_approach.0', 2), 0.95, verb=0.45, dly=0.25)
    her(s, 104, T.sentence('her_x08_final_approach.0', 3), 0.95, verb=0.45, dly=0.25)
    # build 2: brace for impact, timpani, the roll, HOT stuttering, the gap, HOT
    chant(s, 116, 'brace_for_impact', gain=1.1)
    chant(s, 120, 'brace_for_impact', gain=1.15)
    roll(116, 15, 4)
    horn(s, 120, [N('D4'), N('F4'), N('Bb4')], 6.0, 0.7, bright=1.0)
    hot_stutter(126)
    her(s, 129.5, T.clip('her_08_final_approach.1'), 1.0, verb=0.2)
    s.build(31, 2, k['snare'], gap=1.0, hp=900, buses=('drums', 'tops', 'sub', 'bass', 'music', 'fx', 'lead'))
    crew(s, 131, 'hot', ALL, 1.25)
    # drop 2: everything, the choir under it all, the offbeat horns, then double-time hats for the second hook
    drums(s, k, 33, 8, **big)
    drums(s, k, 41, 8, **double)
    s.kit(33, 16, [(k2['snare'], '....x.......x...', 0.45, 0.15, None), (k2['rim'], '..........x....x', 0.3, -0.25, None)])
    eightoeight(33, 16)
    riff(33, 16, 0.9)
    stabs(33, 16, 0.5)
    bed(33, 16, choir=True)
    hook(132)
    hook(164)
    clap = k['clap']
    for b in [188 + j * 0.5 for j in range(16)]:                 # the stadium claps on every eighth, last two bars
        s.add('drums', b, clap, 0.5, pan=0.3 * np.sin(b))
    drop_hit(s, 132, N('Eb1'))
    drop_hit(s, 164, N('Eb1'), impact=False)
    fills(s, k, (36, 40, 44))
    for b in (147, 163, 179):
        hat_roll(s, k, b, 1.0, 8)
    chant(s, 194, 'kay_so')
    # outro: the riff and claps, no kick
    drums(s, k, 49, 4, '................', '....x.......x...', 'x.x.x.x.x.x.x.x.', clap='....x.......x...')
    riff(49, 4, 0.75)
    ending(s, k, 53, chord_fn=lambda b: (horn(s, b, [N('Eb4'), N('G4'), N('Bb4')], 3.0, 1.1, bright=1.2),
                                          s.add('music', b, s._memo(('choir', 0), lambda: h.choir([N('Eb3'), N('G3'), N('Bb3')], 4 * s.beat)), 0.6),
                                          sub(s, b, N('Eb1'), 3)))
    return s, dict(levels=dict(kick=-12.0, drums=-16.0, sub=-14.5, lead=-19.0, music=-20.5),
                   drums_comp=(-22, 4, 4, 70, 0.55), master=dict(lufs=-8.0, clip_db=3.0))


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
        print(f'{name}: {y.shape[1] / SR / 60:.0f}:{y.shape[1] / SR % 60:04.1f}, rendered in {time.time() - t:.0f} s', flush=True)

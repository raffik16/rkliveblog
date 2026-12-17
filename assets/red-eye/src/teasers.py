"""Red Eye: a 14-bar teaser of each song, to choose which get built in full.

usage: python3 -I teasers.py <out dir> [track numbers...]

Every teaser: bar 0 the producer tag, bars 1-4 the song's build, bars 5-12 the drop with the hook and its
answers, bar 13 a last hit and the album's sign-off: "Say cheese, motherfuckers!", then the crowd's "KAY-SO!".
Explicit: the hooks are the explicit versions in ../vocals.json (each keeps its clean version for radio edits).
The builds, drops and lines follow ../ALBUM.md; the vocals are ../vocals.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import hiphop as h  # noqa: E402
from hiphop import N, SR, gb, studio, vox, onset  # noqa: E402
from cut import segments  # noqa: E402

T = h.Takes()
ALL = ('crew_a', 'crew_b')

HIPHOP = dict(
    levels=dict(kick=-13.0, drums=-17.5, tops=-27.0, sub=-15.5, bass=-18.5, music=-21.0, lead=-21.5, vox=-12.0,
                fx=-24.0, amb=-27.0),
    drums_comp=(-22, 4, 6, 80, 0.45),
    sc=dict(depth=2.5, release=0.12, buses=dict(sub=1.0, bass=0.7, music=0.3, mverb=0.4, vverb=0.3)),
    duck=dict(depth=2.5, lo=900, hi=5000),
    verb=dict(seconds=1.8, pre=0.03, rel=-13, eq=(('hp', 250), ('lp', 6000))),
    master=dict(lufs=-8.5, clip_db=2.5))


# ------------------------------------------------------------------ helpers
def her(s, beat, y, gain=1.0, verb=0.12, dly=0.0, dbl=0.0, octave=0.0):
    """One of her lines with its onset on the beat; optional double and an octave-down shadow"""
    y = np.asarray(y, float)
    lead = onset(y)
    s.vocal(beat, (y, lead), gain, 0.0, verb, dly)
    if dbl:
        d = vox.double(vox.chain(y))
        s.vocal(beat, (d, lead), dbl, processed=True)
    if octave:
        s.vocal(beat, (vox.shift(y, -12), lead), octave, 0.0)


def crew(s, beat, line, who=ALL, gain=1.0, verb=0.08, dly=0.0):
    y, lead = s._memo(('crew', line, who), lambda: h.stack(T.crew(line, who)))
    s.vocal(beat, (y, lead), gain, 0.0, verb, dly, processed=True)


def tag(s, beat=0.0, which='her_00_tag.0'):
    her(s, beat, T.clip(which, 0.02, 0.4), 0.9, verb=0.5, dly=0.35)


def drums(s, k, bar0, bars, kick, snare, hats, clap=None, ohat=None, shaker=None, rim=None, g=1.0):
    parts = [(k['kick'], kick, 1.0 * g, 0, 'kick'), (k['snare'], snare, 1.0 * g, 0, None)]
    if clap:
        parts.append((k['clap'], clap, 0.6 * g, 0, None))
    if rim:
        parts.append((k['rim'], rim, 0.5 * g, 0.2, None))
    parts.append((k['hat'], hats, 0.45 * g, 0.25, None, 'tops'))
    if ohat:
        parts.append((k['ohat'], ohat, 0.35 * g, -0.2, None, 'tops'))
    if shaker:
        parts.append((k['shaker'], shaker, 0.3 * g, -0.35, None, 'tops'))
    s.kit(bar0, bars, parts)


def sub(s, beat, m, beats, drive=2.0):
    s.add('sub', beat, s._memo(('808', m, round(beats, 3)), lambda: gb.k808(m, beats * s.beat, 0.03, drive)), 0.9)


def keys(s, beat, notes, beats, gain=0.8):
    s.add('music', beat, s._memo(('rh', tuple(notes), round(beats, 3)), lambda: h.rhodes(notes, beats * s.beat)), gain)


def pno(s, beat, m, beats, gain=0.8, oct_=True):
    y = s._memo(('pno', m, round(beats, 3), oct_), lambda: (h.octaves if oct_ else h.piano)(m, beats * s.beat))
    s.add('music', beat, y, gain)
    s.add('mrev', beat, y, gain * 0.25)


def horn(s, beat, notes, beats, gain=0.9, bright=1.0):
    y = s._memo(('horn', tuple(notes), round(beats, 3), bright), lambda: h.horns(notes, beats * s.beat, bright))
    s.add('lead', beat, y, gain)
    s.add('mrev', beat, y.mean(0), gain * 0.3)


def strings(s, beat, notes, beats, gain=0.5):
    s.add('music', beat, s._memo(('str', tuple(notes), round(beats, 3)), lambda: h.strings(notes, beats * s.beat)), gain)


def ending(s, k, bar, chord=None, chord_fn=None, signoff='say_cheese_motherfuckers'):
    """The last bar: a hit, then the album's sign-off from both crews, and the crowd answers with the name.
    signoff='say_cheese_everybody' for the clean edits"""
    b = bar * 4
    s.add('kick', b, k['kick'], 1.1)
    s.kicks.append(s.time(b))
    s.add('fx', b, s._memo('crash', studio.crash), 0.7)
    s.add('fx', b, s._memo('impact', studio.impact), 0.7)
    if chord_fn:
        chord_fn(b)
    crew(s, b + 0.5, signoff, ALL, 1.1)
    crew(s, b + 3.5, 'kay_so', ALL, 1.1, verb=0.25, dly=0.3)


def drop_hit(s, beat, root, impact=True):
    """Everything lands at once: a reversed cymbal sucking into the downbeat, an impact, a long 808 on the root"""
    s.rev_crash(beat, 2.0, 0.55)
    if impact:
        s.add('fx', beat, s._memo('impact', studio.impact), 0.6)
    s.add('sub', beat, s._memo(('boom', root), lambda: gb.k808(root, 2.6 * s.beat, 0.07, 2.4, 1.2 * s.beat)), 0.8)


def hat_roll(s, k, beat, beats=1.0, per_beat=8, gain=0.4):
    """Hats speeding up to the next phrase"""
    n = int(beats * per_beat)
    for j in range(n):
        s.add('tops', beat + j / per_beat, k['hat'], gain * (0.5 + 0.5 * j / n), 0.25)


def fills(s, k, bars=(8, 12), gain=0.5):
    for bar in bars:
        s.fill(bar, k['snare'], gain)


def up_chop(who='crew_a', k=0):
    """The first 'UP!' of the 'UP! UP! UP!' take"""
    x = T.clip(f'design_{who}_{k}.up_up_up', 0.01, 0.05)
    seg = segments(x, -30, min_gap=0.05)[0]
    return vox.cut(x, max(0, seg[0] - 0.01), seg[1] + 0.05, 0.002, 0.02)


def render(fn, out):
    t = time.time()
    s, cfg = fn()
    y = s.finish(studio.merge(HIPHOP, cfg))
    gb.write(os.path.join(out, fn.__name__ + '.wav'), y)
    print(f'{fn.__name__}: {y.shape[1] / SR:.1f} s, rendered in {time.time() - t:.0f} s', flush=True)


# ------------------------------------------------------------------ 1 · Wheels Up: G-funk, 94 BPM, E-flat minor
def t1_wheels_up():
    s = h.Teaser(94, 14, swing=0.12)
    k = h.kit('gfunk')
    Ebm9, Abm9 = [N('Eb3'), N('Gb3'), N('Bb3'), N('Db4'), N('F4')], [N('Ab3'), N('B3'), N('Eb4'), N('Gb4'), N('Bb4')]
    for bar in range(0, 13):
        c = Ebm9 if bar % 2 == 0 else Abm9
        keys(s, bar * 4, c, 1.5, 0.7)
        keys(s, bar * 4 + 2.5, c, 1.0, 0.5)
    line = [(0, 'Eb2', .75), (1, 'Eb2', .25), (1.5, 'Gb2', .5), (2.5, 'Bb1', .5), (3, 'Db2', .5), (3.5, 'Eb2', .5),
            (4, 'Ab1', .75), (5, 'Ab1', .25), (5.5, 'B1', .5), (6.5, 'Eb2', .5), (7, 'Gb2', .25), (7.25, 'F2', .25), (7.5, 'Db2', .5)]
    for bar in range(1, 13, 2):
        prev = None
        for b, n, d in line:
            s.bass(bar * 4 + b, N(n), d * s.beat, kind='tri', cutoff=(900, 300), res=0.2, drive=1.3, sub=0.9,
                   glide_from=prev if d <= .25 else None)
            prev = N(n)
    s.sweeps.append(('music', 0, 18, 500, 9000, 'lp'))
    s.sweeps.append(('bass', 0, 18, 300, 6000, 'lp'))
    # build: the captain, a countdown, the roll, half a bar of nothing, WHEELS UP
    tag(s, 0.0)
    her(s, 4.5, T.clip('design_captain_0.flight_attendants_prepare_for_takeoff'), 0.85, verb=0.2)
    s.kit(1, 4, [(k['hat'], 'x.x.x.x.x.x.x.x.', 0.35, 0.25, None, 'tops'), (k['shaker'], 'xxxxxxxxxxxxxxxx', 0.2, -0.3, None, 'tops')])
    for b, line_ in ((8, 'three'), (12, 'two'), (16, 'one')):
        crew(s, b, line_, ('crew_a',))
    s.build(3, 2, k['snare'], gap=1.0, hp=700, buses=('drums', 'tops', 'sub', 'bass', 'music', 'fx', 'lead'))
    crew(s, 19, 'wheels_up', ('crew_a',), 1.1)
    # drop
    drums(s, k, 5, 8, 'x.....x...x.....', '....x.......x...', 'x.x.x.x.x.x.x.x.', clap='....x.......x...',
          ohat='..............x.', shaker='o.o.o.o.o.o.o.o.')
    lead = [(22.5, 'Bb5', .5), (23, 'Db6', .5), (23.5, 'Eb6', 1.5), (30.5, 'Db6', .5), (31, 'Bb5', .5), (31.5, 'Ab5', .5),
            (32, 'Bb5', 1.5), (38.5, 'Bb5', .5), (39, 'Db6', .5), (39.5, 'F6', .5), (40, 'Eb6', 2.0)]
    s.add('lead', 0, h.studio.glide_line([(b, N(n), d) for b, n, d in lead], s.beat, s.n, glide=0.09, vib=0.3, vib_hz=5.8,
                                          voices=((0, 0, 0.0), (1, 5, 0.0)), cutoff=3800, drive=1.4), 0.8)
    # the hook: sung, the talkbox answering "wheels up" in the gaps, the last two lines the explicit ones
    for i, bar in enumerate((5, 7)):
        her(s, bar * 4, h.sung(T.sentence('her_01_wheels_up.1', i), 3, 'minor', 0.7), 1.0, verb=0.15, dbl=0.45)
    for i, bar in enumerate((9, 11)):
        her(s, bar * 4, h.sung(T.sentence('her_x01_wheels_up.1', i), 3, 'minor', 0.7), 1.0, verb=0.15, dbl=0.45)
    e = T.ix['her_01_wheels_up.2']
    tb = s._memo('tb', lambda: h.talkbox(T, 'her_01_wheels_up.2', [N(n) for n in ('Bb4', 'Db5', 'Bb4', 'Eb5', 'Db5', 'Bb4', 'Ab4', 'Ab4', 'Bb4')], s.beat))
    w = e['words']
    a, b_ = 0.0, w[1]['t1'] - e['t0'] + 0.35          # "Wheels... up."
    piece = tb[int(a * SR):int(b_ * SR)].copy()
    piece[-int(0.05 * SR):] *= np.linspace(1, 0, int(0.05 * SR))
    for beat in (26, 34):
        s.add('lead', beat, piece, 0.95)
    crew(s, 32.5, 'red_eye', ('crew_b',))
    crew(s, 41.5, 'top_down', ('crew_b',))
    crew(s, 49.5, 'wheels_the_fuck_up', ('crew_a',), 1.1)
    drop_hit(s, 20, N('Eb1'))
    fills(s, k)
    ending(s, k, 13, chord_fn=lambda b: (keys(s, b, Ebm9, 4, 0.8), sub(s, b, N('Eb1'), 3)))
    return s, dict(levels=dict(lead=-22.0))


# ------------------------------------------------------------------ 2 · Map of Lights: late-90s West Coast, 92 BPM, A minor
def t2_map_of_lights():
    s = h.Teaser(92, 14, swing=0.04)
    k = h.kit('hard')
    prog = [('A', ['A3', 'C4', 'E4', 'A4']), ('F', ['F3', 'A3', 'C4', 'F4']), ('D', ['D3', 'F3', 'A3', 'D4']),
            ('E', ['E3', 'G#3', 'B3', 'E4'])]
    shape = [0, 2, 0, 1, 0, 2, 3, 2]
    for bar in range(0, 13):
        root, tones = prog[bar % 4]
        for j, i in enumerate(shape):
            pno(s, bar * 4 + j * 0.5, N(tones[i]), 0.5, 0.75 if j % 4 == 0 else 0.55)
        if bar >= 3:
            strings(s, bar * 4, [N(t) for t in tones[:3]], 4, 0.45)
        if bar >= 5:
            sub(s, bar * 4, N(root + '1') if root != 'D' else N('D2'), 3.5)
    tag(s, 0.0)
    for bar, i in ((1, 2), (2, 3), (3, 4)):
        her(s, bar * 4, T.clip(f'her_02_map_of_lights.{i}'), 1.0, verb=0.3, dly=0.25)
    her(s, 16, T.clip('her_x02_map_of_lights.1'), 1.0, verb=0.25, dly=0.3)
    s.mutes.append((('music', 'mrev', 'sub', 'drums', 'tops', 'fx'), 19, 20))
    crew(s, 19, 'look', ('crew_a',), 1.1)
    drums(s, k, 5, 8, 'x.........x.x...', '....x.......x...', 'x.x.x.x.x.x.x.x.', ohat='......x.........')
    for i, bar in enumerate((5, 7)):
        her(s, bar * 4, T.sentence('her_02_map_of_lights.0', i), 1.0, verb=0.15, octave=0.28)
    for i, bar in enumerate((9, 11)):
        her(s, bar * 4, T.sentence('her_x02_map_of_lights.0', i), 1.0, verb=0.15, octave=0.28)
    crew(s, 34.5, 'lights', ('crew_b',))
    crew(s, 42.5, 'higher', ('crew_a',))
    crew(s, 49.5, 'look_at_this_shit', ('crew_a',), 1.05)
    drop_hit(s, 20, N('A1'))
    fills(s, k)
    hat_roll(s, k, 35)
    ending(s, k, 13, chord_fn=lambda b: (pno(s, b, N('A2'), 4, 0.9), sub(s, b, N('A1'), 3)))
    return s, dict(levels=dict(drums=-16.5, music=-20.0, sub=-18.0), drums_eq=(('hp', 110), ('peak', 4000, 1.0, 2.0)))


# ------------------------------------------------------------------ 3 · Altitude: stadium anthem, 100 BPM, C minor
def t3_altitude():
    s = h.Teaser(100, 14, swing=0.06)
    k = h.kit('stadium')
    prog = [['C3', 'G3', 'C4', 'Eb4', 'G4'], ['Ab2', 'Eb3', 'Ab3', 'C4', 'Eb4'], ['Eb3', 'Bb3', 'Eb4', 'G4', 'Bb4'],
            ['Bb2', 'F3', 'Bb3', 'D4', 'F4']]
    roots = ['C2', 'Ab1', 'Eb2', 'Bb1']
    for bar in range(0, 13):
        notes = [N(n) for n in prog[bar % 4]]
        for b in (0, 1.5, 3):
            y = s._memo(('stab', bar % 4, b), lambda notes=notes: sum(h.piano(m, 0.35 * s.beat, 0.9) for m in notes) / 3)
            s.add('music', bar * 4 + b, y, 0.8)
            s.add('mrev', bar * 4 + b, y, 0.3)
        if bar >= 5:
            sub(s, bar * 4, N(roots[bar % 4]), 3.5)
    s.sweeps.append(('music', 0, 18, 400, 10000, 'lp'))
    tag(s, 0.0)
    ups = [up_chop('crew_a', i) for i in range(3)]
    upst = s._memo('ups', lambda: h.stack(ups, octave=0.25))
    beats = [4, 5, 6, 7, 8, 9, 10, 11] + [12 + j * 0.5 for j in range(8)] + [16 + j * 0.25 for j in range(8)]
    for j, b in enumerate(beats):
        s.vocal(b, upst, 0.55 + 0.45 * j / len(beats), processed=True)
    her(s, 18, T.clip('her_x03_altitude.1'), 1.0, verb=0.2)
    s.build(3, 2, k['snare'], gap=1.0, hp=900)
    crew(s, 19, 'altitude', ALL, 1.15)
    clap = studio.clap(5, tail=0.26, f=1100, body=0.3)
    for bar in range(5, 13):
        for b in (1, 3):
            for d, g in ((0, 0.7), (0.012, 0.5), (0.021, 0.45)):
                s.add('drums', None, clap, g, pan=(d * 30 - 0.3), sec=s.time(bar * 4 + b) + d)
            s.add('mrev', bar * 4 + b, clap, 0.35)
    drums(s, k, 5, 8, 'x.....x.x.......', '....x.......x...', 'x.x.x.x.x.x.x.x.', ohat='..x...x...x...x.')
    lines = [(20, T.clip('her_03_altitude.0')), (24, T.clip('her_03_altitude.1')), (28, T.sentence('her_x03_altitude.0', 0)),
             (36, T.sentence('her_x03_altitude.0', 1)), (44, T.clip('her_x03_altitude.1')), (48, T.clip('her_03_altitude.4'))]
    for b, y in lines:
        her(s, b, y, 1.0, verb=0.15, dbl=0.4)
    for b in (22, 26, 34, 46, 50):
        crew(s, b, 'altitude', ALL, 1.1)
    crew(s, 42, 'too_fucking_high', ('crew_b',), 1.05)
    drop_hit(s, 20, N('C2'))
    fills(s, k)
    hat_roll(s, k, 35)
    hat_roll(s, k, 43)
    ending(s, k, 13, chord_fn=lambda b: (pno(s, b, N('C3'), 4, 0.9), sub(s, b, N('C2'), 3)))
    return s, dict(levels=dict(music=-20.0))


# ------------------------------------------------------------------ 5 · Turbulence: West bounce, then the switch to boom bap
def t5_turbulence():
    s = h.Teaser(96, 14, swing=0.12)
    kg, kb = h.kit('gfunk'), h.kit('boombap')
    s.add('amb', 0, h.cabin(14 * 4 * s.beat), 0.6)
    tag(s, 0.0)
    s.add('fx', 8, h.alarm(11, s.beat), 0.5)
    for bar in (1, 2, 3):
        her(s, bar * 4, T.clip(f'her_05_turbulence.{bar}'), 1.0, verb=0.25, dly=0.2)
    s.build(3, 2, kg['snare'], gap=1.0, hp=900)
    crew(s, 19, 'hold_the_fuck_on', ('crew_a',), 1.1)
    # drop 1: the West Coast bounce
    prog = [('D', [N('D3'), N('F3'), N('A3'), N('C4')]), ('Bb', [N('Bb2'), N('D3'), N('F3'), N('A3')]),
            ('G', [N('G2'), N('Bb2'), N('D3'), N('F3')]), ('A', [N('A2'), N('C#3'), N('E3'), N('G3')])]
    for bar in range(0, 9):
        r, c = prog[bar % 4]
        keys(s, bar * 4, c, 1.5, 0.55)
        keys(s, bar * 4 + 2.5, c, 1.0, 0.4)
        if bar >= 5:
            for b, dn, d in ((0, 0, .75), (1.5, 0, .5), (2.5, 7, .5), (3.25, 12, .25), (3.5, 10, .5)):
                s.bass(bar * 4 + b, N(r + '2') + dn - (12 if r in ('Bb', 'G', 'A') else 0), d * s.beat, kind='tri',
                       cutoff=(900, 300), drive=1.4, sub=0.9)
    drums(s, kg, 5, 4, 'x.....x...x.....', '....x.......x...', 'x.x.x.x.x.x.x.x.', clap='....x.......x...')
    lead = [(22.5, 'A5', .5), (23, 'C6', .5), (23.5, 'D6', 1.5), (30.5, 'F6', .5), (31, 'E6', .5), (31.5, 'D6', 1.0)]
    s.add('lead', 0, studio.glide_line([(b, N(n), d) for b, n, d in lead], s.beat, s.n, glide=0.09, vib=0.3, vib_hz=6.0,
                                        voices=((0, 0, 0.0), (1, 5, 0.0)), cutoff=3600, drive=1.4), 0.7)
    # the switch: masks down, the tape stops, East Coast boom bap
    s.tape_stop(34, 2)
    crew(s, 35, 'masks_down', ('crew_b',), 1.1)
    riff = [(0, 'D5', .5), (0.5, 'A4', .5), (1, 'F4', 1), (2, 'E4', .5), (2.5, 'F4', .5), (3, 'A4', 1)]
    for bar in range(9, 13):
        for b, n, d in riff:
            pno(s, bar * 4 + b, N(n), d, 0.6, oct_=False)
        sub(s, bar * 4, N('D2'), 1.5)
        sub(s, bar * 4 + 2.5, N('D2') if bar % 2 else N('A1'), 1.0)
    s.add('amb', 36, gb.crackle(int(18 * 4 * s.beat * SR)), 1.0)
    drums(s, kb, 9, 4, 'x.......xx......', '....x.......x...', 'x.x.x.x.x.x.x.x.', ohat='.......x........')
    for i, b in enumerate((20, 28, 36, 44)):
        her(s, b, T.sentence('her_x05_turbulence.0', i), 1.0, verb=0.12, dbl=0.4)
    crew(s, 26, 'shake', ('crew_a',))
    crew(s, 42, 'shake', ('crew_a',))
    crew(s, 50, 'oh_shit', ALL, 1.05)
    drop_hit(s, 20, N('D2'))
    drop_hit(s, 36, N('D2'))
    hat_roll(s, kg, 31)
    fills(s, kb, bars=(12,))
    ending(s, kb, 13, chord_fn=lambda b: (pno(s, b, N('D3'), 4, 0.9), sub(s, b, N('D2'), 3)))
    return s, dict(levels=dict(amb=-30.0))


# ------------------------------------------------------------------ 6 · Closest Thing: the slow jam, 84 BPM, A-flat major
def t6_closest_thing():
    s = h.Teaser(84, 14, swing=0.14)
    k = h.kit('soft')
    prog = [('Ab', ['Ab3', 'C4', 'Eb4', 'G4', 'Bb4']), ('F', ['F3', 'Ab3', 'C4', 'Eb4', 'G4']),
            ('Db', ['Db3', 'F3', 'Ab3', 'C4', 'Eb4']), ('Eb', ['Eb3', 'Ab3', 'Bb3', 'Db4', 'F4'])]
    for bar in range(0, 13):
        r, c = prog[bar % 4]
        notes = [N(n) for n in c]
        keys(s, bar * 4, notes, 3.5, 0.75)
        keys(s, bar * 4 + 2.5, notes[1:], 1.0, 0.35)
        strings(s, bar * 4, notes[:3], 4, 0.3 if bar < 3 else 0.45)
        if bar >= 5:
            root = N(r + '2') - (12 if r in ('Ab',) else 0)
            for b, dn, d in ((0, 0, 1.5), (2.5, 7, .5), (3, 12, 1.0)):
                s.bass(bar * 4 + b, root + dn, d * s.beat, kind='sine', cutoff=(700, 300), drive=1.2, sub=1.0)
    tag(s, 0.0, 'her_00_tag.2')
    her(s, 12, T.clip('her_06_closest_thing.2', 0.02, 0.4), 0.9, verb=0.35, dly=0.35)
    s.add('fx', 16, studio.reverse_swell(studio.crash(), 3.5 * s.beat), 0.5)
    s.mutes.append((('music', 'fx'), 19.5, 20))
    drums(s, k, 5, 8, 'x.......x.x.....', '....x.......x...', 'xoxoxoxoxoxoxoxo', rim='....x.......x...', shaker='o.o.o.o.o.o.o.o.', g=0.8)
    for i, bar in enumerate((5, 7)):
        her(s, bar * 4, h.sung(T.sentence('her_06_closest_thing.1', i), 8, 'major', 0.7), 1.0, verb=0.25, dbl=0.45)
    for i, bar in ((0, 9), (1, 11)):
        her(s, bar * 4, h.sung(T.sentence('her_x06_closest_thing.0', i), 8, 'major', 0.7), 1.0, verb=0.25, dbl=0.45)
    drop_hit(s, 20, N('Ab1'), impact=False)
    fills(s, k, bars=(8,), gain=0.3)
    her(s, 35, T.clip('her_06_closest_thing.3', 0.02, 0.3), 0.8, verb=0.3, dly=0.6)
    s.add('music', 52, s._memo('endchord', lambda: h.rhodes([N(n) for n in prog[0][1]], 6 * s.beat)), 0.9)
    tag(s, 53, 'her_00_tag.2')
    return s, dict(levels=dict(vox=-13.0, music=-20.0, drums=-19.5, bass=-21.0, sub=-17.0),
                   verb=dict(seconds=2.4, pre=0.04, rel=-11, eq=(('hp', 200), ('lp', 5500))), master=dict(lufs=-10.0))


# ------------------------------------------------------------------ 7 · Red Eye: chipmunk soul, 95 BPM, B-flat major
def t7_red_eye():
    s = h.Teaser(95, 14, swing=0.18)
    k = h.kit('boombap')
    prog = [('Bb', ['Bb3', 'D4', 'F4', 'A4']), ('G', ['G3', 'Bb3', 'D4', 'F4']), ('Eb', ['Eb3', 'G3', 'Bb3', 'D4']),
            ('F', ['F3', 'A3', 'C4', 'Eb4'])]
    for bar in range(0, 13):
        r, c = prog[bar % 4]
        keys(s, bar * 4, [N(n) for n in c], 3.0, 0.45)
        if bar >= 5:
            sub(s, bar * 4, N(r + '1') if r in ('Bb', 'G', 'A') else N(r + '2'), 1.5)
            sub(s, bar * 4 + 2.5, N(r + '1') if r in ('Bb', 'G', 'A') else N(r + '2'), 1.0)
    s.add('amb', 0, gb.crackle(int(15 * 4 * s.beat * SR)), 1.0)
    chops = [s._memo(('chop', i), lambda i=i: h.chipmunk(h.sung(T.sentence('her_x07_red_eye.0', i), 10, 'major', 0.8)))
             for i in range(2)]
    red = s._memo('red', lambda: h.chipmunk(h.sung(T.word('her_x07_red_eye.0', 0), 10, 'major', 0.8)))
    tag(s, 0.0)
    her(s, 4, T.clip('her_07_red_eye.2'), 1.0, verb=0.2)
    for b in [8, 9, 10, 11] + [12 + j * 0.5 for j in range(8)] + [16 + j * 0.25 for j in range(12)]:
        s.add('lead', b, red, 0.75)
    horn(s, 16, [N('Bb3'), N('D4'), N('F4')], 3.0, 0.6, bright=0.7)
    s.build(3, 2, k['snare'], gap=1.0, hp=800, buses=('drums', 'tops', 'sub', 'bass', 'music', 'fx', 'lead'))
    crew(s, 19, 'still_up', ('crew_a',), 1.1)
    for i, bar in enumerate((5, 7, 9)):
        s.add('lead', bar * 4, chops[i % 2], 1.0)
        s.add('mrev', bar * 4, chops[i % 2], 0.2)
    for bar in (5, 7, 9, 11):
        horn(s, bar * 4, [N('Bb3'), N('D4'), N('F4')], 0.5, 0.8)
        horn(s, bar * 4 + 2.5, [N('Bb3'), N('D4'), N('F4')], 0.25, 0.6)
        horn(s, bar * 4 + 7.5, [N('A3'), N('C4'), N('F4')], 0.5, 0.7)
    drums(s, k, 5, 8, 'x......x.x......', '....x.......x...', 'x.x.x.x.x.x.x.x.', ohat='..............x.')
    crew(s, 26.5, 'up_all_fucking_night', ('crew_b',), 1.05)
    crew(s, 42.5, 'morning', ('crew_a',))
    her(s, 44, T.clip('her_x07_red_eye.1'), 1.0, verb=0.18, dbl=0.4)
    crew(s, 50.5, 'damn', ('crew_b',))
    drop_hit(s, 20, N('Bb1'))
    fills(s, k)
    ending(s, k, 13, chord_fn=lambda b: (horn(s, b, [N('Bb3'), N('D4'), N('F4')], 2.0, 1.0), sub(s, b, N('Bb1'), 3)))
    return s, dict(levels=dict(lead=-20.0, amb=-29.0, sub=-17.5))


# ------------------------------------------------------------------ 8 · Final Approach: horns and stadium drums, 98 BPM, E-flat major
def t8_final_approach():
    s = h.Teaser(98, 14, swing=0.06)
    k = h.kit('stadium')
    roots = ['Eb', 'Ab', 'Bb', 'Eb']
    triads = {'Eb': ['Eb4', 'G4', 'Bb4'], 'Ab': ['Eb4', 'Ab4', 'C5'], 'Bb': ['D4', 'F4', 'Bb4']}
    tag(s, 0.0)
    her(s, 4.5, T.clip('design_captain_0.we_ve_begun_our_final_approach'), 0.85, verb=0.2)
    for bar, r in ((2, 'Eb'), (3, 'Ab'), (4, 'Bb')):
        horn(s, bar * 4, [N(n) for n in triads[r]], 3.0, 0.45 + 0.15 * bar / 4, bright=0.6 + 0.15 * bar)
    for b in (8, 12):
        crew(s, b, 'final_approach', ('crew_a',))
    her(s, 17.5, T.clip('her_08_final_approach.1'), 1.0, verb=0.2)
    s.build(3, 2, k['snare'], gap=1.0, hp=900, buses=('drums', 'tops', 'sub', 'bass', 'music', 'fx', 'lead'))
    crew(s, 19, 'hot', ALL, 1.15)
    riff = [(0, 'Eb5', .5), (0.75, 'Eb5', .25), (1.5, 'G5', .5), (2.5, 'Bb5', 1.0), (4, 'Ab5', .5), (4.75, 'G5', .25),
            (5.5, 'F5', .5), (6.5, 'Eb5', 1.0)]
    for bar in range(5, 13, 2):
        for b, n, d in riff:
            m = N(n)
            horn(s, bar * 4 + b, [m - 7, m - 3 if n[0] in 'GC' else m - 4, m], d, 0.85)
    for bar in range(5, 13):
        r = roots[bar % 4]
        for j in range(8):
            s.bass(bar * 4 + j * 0.5, N(r + '1') + (12 if j % 2 else 0), 0.45 * s.beat, kind='saw', cutoff=(1400, 300), drive=1.6, sub=0.8)
        strings(s, bar * 4, [N(n) - 12 for n in triads[r]], 4, 0.35)
    drums(s, k, 5, 8, 'x.......x.....x.', '....x.......x...', 'x.x.x.x.x.x.x.x.', clap='....x.......x...', ohat='..x...x...x...x.')
    sents = [T.sentence('her_x08_final_approach.0', i) for i in range(4)]
    for b, y in zip((20, 24, 32, 40), sents):
        her(s, b, y, 1.0, verb=0.15, dbl=0.4)
    for b in (22, 30, 44):
        crew(s, b, 'hot', ALL, 1.1)
    crew(s, 37, 'hot_as_fuck', ALL, 1.05)
    crew(s, 50, 'melt_it', ('crew_b',))
    drop_hit(s, 20, N('Eb1'))
    fills(s, k)
    hat_roll(s, k, 35)
    ending(s, k, 13, chord_fn=lambda b: (horn(s, b, [N('Eb4'), N('G4'), N('Bb4')], 2.0, 1.0), sub(s, b, N('Eb1'), 3)))
    return s, dict(levels=dict(lead=-20.0))


# ------------------------------------------------------------------ 9 · Wheels Down: the landing, 90 BPM, F minor
def t9_wheels_down():
    s = h.Teaser(90, 14, swing=0.16)
    k = h.kit('boombap')
    chords = [('F', ['F4', 'Ab4', 'C5']), ('Db', ['Db4', 'F4', 'Ab4']), ('Bb', ['Bb3', 'Db4', 'F4']), ('C', ['C4', 'E4', 'G4'])]
    tag(s, 0.0)
    her(s, 4, T.clip('her_09_wheels_down.1'), 1.0, verb=0.2)
    clap = studio.clap(5, tail=0.2, f=1150, body=0.2)
    claps = [4 + j for j in range(8)] + [12 + j * 0.5 for j in range(14)] + [20 + j for j in range(32) if j % 2 == 1]
    for b in claps:
        for d, g, p in ((0, 0.6, -0.4), (0.011, 0.5, 0.3), (0.019, 0.45, -0.1), (0.027, 0.4, 0.45)):
            s.add('drums', None, clap, g, p, sec=s.time(b) + d)
    for b in (12, 16):
        crew(s, b, 'wheels_down', ('crew_a',))
    s.build(4, 1, k['snare'], gap=1.0, hp=900, buses=('drums', 'tops', 'sub', 'bass', 'music', 'fx', 'lead'))
    crew(s, 19, 'touchdown', ALL, 1.15)
    for bar in range(1, 13):
        r, c = chords[bar % 4]
        if bar >= 5:
            horn(s, bar * 4, [N(n) for n in c], 0.75, 0.85)
            horn(s, bar * 4 + 1.5, [N(n) for n in c], 0.5, 0.65)
            sub(s, bar * 4, N(r + '1') if r in ('Bb', 'C') else N(r + '1') + (12 if r == 'Db' else 0), 2.0)
        keys(s, bar * 4, [N(n) - 12 for n in c], 3.5, 0.4)
    drums(s, k, 5, 8, 'x.......xx......', '....x.......x...', 'x.x.x.x.x.x.x.x.', ohat='......x.........')
    for b, i in ((20, 0), (24, 1), (28, 2), (32, 3), (36, 4), (44, 5)):
        her(s, b, T.sentence('her_x09_wheels_down.0', i), 1.0, verb=0.15, dbl=0.4)
    for b in (22, 30):
        crew(s, b, 'touchdown', ALL, 1.1)
    crew(s, 48, 'damn_right', ('crew_b',))
    crew(s, 50, 'touchdown_motherfucker', ('crew_a',), 1.1)
    drop_hit(s, 20, N('F1'))
    fills(s, k)
    crew(s, 42, 'west', ('crew_b',))
    crew(s, 43, 'east', ('crew_a',))
    ending(s, k, 13, chord_fn=lambda b: (horn(s, b, [N('F4'), N('Ab4'), N('C5')], 2.0, 1.0), sub(s, b, N('F1'), 3)))
    return s, dict(levels=dict(lead=-20.5))


TEASERS = {1: t1_wheels_up, 2: t2_map_of_lights, 3: t3_altitude, 5: t5_turbulence, 6: t6_closest_thing,
           7: t7_red_eye, 8: t8_final_approach, 9: t9_wheels_down}

if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for n in [int(a) for a in sys.argv[2:]] or list(TEASERS):
        gb.RNG = np.random.default_rng(11)
        render(TEASERS[n], out)

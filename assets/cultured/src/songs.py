"""Cultured: five cheeses, five genres. Every song walks its cheese's real process, step by step, in US units.

usage: python3 -I songs.py <out dir> [1 2 3 4 5]

1 Parmigiano (Nonno's Waltz)        folk waltz, 3/4, 138       Nonno and the village
2 Roquefort (Down Into the Stone)   dark chanson, swung, 84    her, in a cave
3 Epoisses (Wash It)                slow-burn funk, 96         the Baron, her falsetto line
4 Burrata (Pull Me Apart)           Italo disco, 120           Marco and her, a duet
5 Mimolette (Let the Mites In)      new wave, 152              her deadpan robot and the gang

The band is band.py (no samples); the voices are ../vocals: spoken lines as ElevenLabs said them, sung lines
moved onto their melodies (singer.py) and re-sung by Voice Changer v2 (voices.Takes.sung), then nudged onto
their notes the way a vocal producer would (fix). Mixing and mastering is Never Looked Better's studio.
"""
import copy
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'red-eye', 'src'))
import hiphop as h  # noqa: E402  (puts Never Looked Better's lib and songs.Full on the path)
from hiphop import SR, gb, studio, vox, vt, onset  # noqa: E402
from songs import Full  # noqa: E402  (Never Looked Better's)
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import band  # noqa: E402
import melodies  # noqa: E402
from voices import Takes  # noqa: E402

N = gb.note
T = Takes()
_active_db = studio.active_db


def _active_db_safe(x, floor=-45):
    """studio.active_db, except a bus quieter than its floor (a faint delay send) is measured against its own
    loudest moments instead of reading as silence, which would have it turned up by 100 dB"""
    v = _active_db(x, floor)
    if v <= -119.0 and np.abs(x).max() > 0:
        return _active_db(x, -200)
    return v


studio.active_db = _active_db_safe
RED = h.Takes()                                      # Red Eye's takes: her producer tag


# ================================================================== shared
def song(bpm, bars, bpb=4):
    s = Full(bpm, bars * bpb / 4, 0.0)
    s.bpb = bpb
    s.cues = []
    return s


def cue(s, beat, kind, **kw):
    s.cues.append(dict(t=round(float(s.time(beat)), 3), kind=kind, **kw))


def natural(y, air=1.5, presence=1.5, comp=3, hp=90):
    """A gentle vocal chain for voices that should sound like people in a room, not a radio hook"""
    return vox.chain(y, air=air, presence=presence, comp=comp, drive=1.1, hp=hp)


def say(s, beat, id_, gain=1.0, verb=0.15, dly=0.0, most=None, pan=0.0, chain=natural, bus='vox'):
    """A spoken line with its first sound on the beat, squeezed to `most` seconds if it runs longer"""
    y = s._memo(('say', id_, most), lambda: _said(id_, most))
    lead = onset(y)
    s.vocal(beat, (chain(y), lead), gain, pan, verb, dly, bus=bus, processed=True)
    # every word's time in the song, for the captions: where forced alignment found it in the take, moved by
    # where the clip was cut and placed (and squeezed, if it was)
    e = T.ix[id_]
    raw = T.clip(id_)
    ratio = len(y) / len(raw)
    start = float(s.time(beat)) - lead
    cut0 = max(0.0, e['t0'] - 0.03)
    aligned = T.aligned_words(id_)
    shown = display_words(T, id_, len(aligned))
    words = [dict(w=w, t=round(start + (a - cut0) * ratio, 3), e=round(start + (b - cut0) * ratio, 3))
             for w, (_, a, b) in zip(shown, aligned)]
    cue(s, beat, 'line', id=id_, who=e['voice'], text=' '.join(shown), dur=round(len(y) / SR - lead - 0.1, 2), words=words)


def display_words(T_, id_, n):
    """A said line's words as the lyric sheet spells them ("Puglia", not the voice's "Pool-ya")"""
    base, k = id_.rsplit('.', 1)
    line = T_.lines[base]
    shown = line['lyric'][int(k)].split()
    if len(shown) == n:
        return shown
    said = T_.ix[id_]['text'].split()
    return said if len(said) == n else (shown + [''] * n)[:n]


def _said(id_, most):
    y = T.clip(id_)
    if most and len(y) / SR > most:
        y = h.fit(y, most)
    return y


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


def sung_line(s, beat, id_, k, gain=1.0, verb=0.2, dly=0.0, strength=0.7, shift=0.0, pan=0.0, bus='vox', chain=natural,
              dbl=0.0, guide=False):
    """Line k of a sung id on the beat its first note is written on. shift: semitones (a key change)"""
    def make():
        y, lead = T.sung(id_, k, use_guide=guide)
        notes = melodies.lines(id_)[k]
        y = fix(y, lead, notes, s.beat, strength) if strength else y
        if shift:
            y = vox.shift(y, shift)
        return chain(y), lead
    y, lead = s._memo(('sung', id_, k, strength, shift, guide), make)
    s.vocal(beat, (y, lead), gain, pan, verb, dly, bus=bus, processed=True)
    if dbl:
        d = s._memo(('dbl', id_, k, shift), lambda: vox.double(y))
        s.vocal(beat, (d, lead), dbl, bus=bus, processed=True)
    cue(s, beat, 'sung', id=id_, k=k, who=T.lines[id_]['voice'], text=T.lines[id_]['lyric'][k],
        dur=round(melodies.length(id_, k) * s.beat, 2), **sung_timing(s, beat, id_, k))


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
    if len(shown) != len(sing):                               # "P H" is sung as two words and shown as "pH"
        merged, mc = [], []
        for w, c in zip(sing, counts):
            if merged and len(re.sub(r'\W', '', w)) == 1 and len(re.sub(r'\W', '', merged[-1])) <= 2:
                merged[-1] += w
                mc[-1] += c
            else:
                merged.append(w)
                mc.append(c)
        counts = mc if len(merged) == len(shown) else counts
    words, i = [], 0
    for w, c in zip(shown if len(counts) == len(shown) else sing, counts):
        words.append(dict(w=w, t=round(syl[i][0], 3), e=round(syl[i + c - 1][1], 3)))
        i += c
    return dict(words=words, syl=[[round(a, 3), round(b, 3)] for a, b in syl])


def heard(y, lead, drop_db=20.0):
    """How long a clip is heard: from its first sound until it falls drop_db under its loudest moment (the
    room's tail left out), in seconds"""
    m = y.mean(0) if y.ndim > 1 else y
    w = int(0.01 * SR)
    k = len(m) // w
    e = np.sqrt(np.mean(m[:k * w].reshape(k, w) ** 2, 1))
    on = np.where(e > e.max() * 10 ** (-drop_db / 20))[0]
    return round(max(0.1, (on[-1] + 1) * w / SR - lead), 2)


def gang(s, beat, k, loud=1.0, seed=0, n=18, verb=0.08):
    """Every voice shouting gang line k (vocals.json 'gang'), spread into a crowd"""
    y, lead = s._memo(('gang', k, seed, n), lambda: h.crowd(T.shouts(k), n=n, seed=seed, men=0.15, far=0.5, room=0.35))
    s.vocal(beat, (y, lead), 1.2 * loud, 0.0, verb, 0.0, processed=True)
    cue(s, beat, 'gang', text=T.d['gang'][0]['lyric'][k], dur=heard(y, lead))


def tag(s, beat):
    """Her producer tag, the same whisper that opens every Queso Shower track"""
    y = RED.clip('her_00_tag.0', 0.02, 0.4)
    s.vocal(beat, (y, onset(y)), 0.55, 0.0, 0.45, 0.3)


def notes_at(s, bus, events, fn, gain=1.0, pan=0.0, verb=0.0, key=None):
    """events: [(beat, midi or chord, beats)] -> fn(m, seconds) at each, memoized by (key, m, beats)"""
    for b, m, d in events:
        y = s._memo((key or fn.__name__, m if np.ndim(m) == 0 else tuple(m), round(d, 3)), lambda m=m, d=d: fn(m, d * s.beat))
        s.add(bus, b, y, gain, pan)
        if verb:
            s.add('mrev', b, y if np.ndim(y) == 1 else y.mean(0), gain * verb)


def chord_of(name, octave=4):
    """'Am' 'F' 'G7' 'Em7' 'A7' 'Dm' 'Bb' 'C#m' ... -> (bass root midi in octave 2, chord tones near octave)"""
    root = name[0] + ('#' if len(name) > 1 and name[1] == '#' else 'b' if len(name) > 1 and name[1] == 'b' else '')
    rest = name[len(root):]
    r = N(root + '2')
    third = 3 if rest.startswith('m') and not rest.startswith('maj') else 4
    tones = [0, third, 7]
    if '7' in rest:
        tones.append(11 if 'maj7' in rest else 10)
    if '9' in rest:
        tones.append(14)
    base = N(root + str(octave))
    if base > N('E' + str(octave)):
        base -= 12
    return r, [base + t for t in tones]


def fresh_random():
    """Put the shared random generators (drum jitter, noise, strums) back where a fresh run starts them, so a
    song renders the same alone or after others in one run"""
    for m, state in RANDOM_AT_START.items():
        m.RNG.bit_generator.state = copy.deepcopy(state)


def render(fn, out):
    t = time.time()
    fresh_random()
    s, cfg, name = fn()
    y = s.finish(studio.merge(BASE, cfg))
    path = os.path.join(out, name + '.wav')
    n = int((s.end + 3.0) * SR) if hasattr(s, 'end') else y.shape[1]
    y = y[:, :n]
    r = int(2.5 * SR)
    y[:, -r:] *= np.linspace(1, 0, r) ** 2
    gb.write(path, y)
    json.dump(dict(title=name, bpm=round(60 / s.beat, 3), beat=s.beat, bpb=s.bpb, cues=sorted(s.cues, key=lambda c: c['t'])),
              open(os.path.join(out, name + '.cues.json'), 'w'), indent=1, ensure_ascii=False)
    I, tp = studio.loudness(y)
    print(f'{name}: {y.shape[1] / SR:.1f} s, {I:.1f} LUFS, {tp:.1f} dBTP, rendered in {time.time() - t:.0f} s', flush=True)


BASE = dict(sc=dict(depth=0.0), duck=dict(depth=2.5, lo=900, hi=5000),
            master=dict(lufs=-10.0, clip_db=1.5, mono_hz=110,
                        target=dict(sub=-1.0, bass=3.0, lowmid=0.0, upmid=-3.5, air=-8.0)))


# ================================================================== 1 · Parmigiano (Nonno's Waltz)
P_MAP = [('Intro', 0), ('Verse 1', 6), ('Chorus', 14), ('Verse 2', 30), ('Chorus 2', 46), ('Verse 3', 54), ('The hammer', 70),
         ('Bridge', 73), ('Chorus 3 (up a tone)', 82), ('Salute', 98)]
P_VERSE = ['C', 'C', 'G', 'G', 'C', 'F', 'G', 'C']
P_CHORUS = ['C', 'C', 'G7', 'G', 'G', 'G7', 'C', 'C', 'C', 'C', 'F', 'F', 'G', 'G7', 'C', 'C']
P_BRIDGE = ['F', 'C', 'G', 'C', 'F', 'C', 'G', 'G', 'G7']


def parmigiano():
    s = song(138, 101, 3)
    s.end = s.time(101 * 3)
    for name, bar in P_MAP:
        s.section(name, bar)
        cue(s, bar * 3, 'section', name=name)
    B = lambda bar, beat=0.0: bar * 3 + beat              # noqa: E731

    def waltz(bar0, chords, shift=0, g=1.0, guitar=True, bass=True):
        """Oom-pah-pah: the bass on one (root, then the fifth the next bar), the accordion's left hand and a
        guitar on two and three"""
        for i, name in enumerate(chords):
            r, ch = chord_of(name)
            r, ch = r + shift, [m + shift for m in ch]
            bar = bar0 + i
            if bass:
                m = r + (7 if i % 2 else 0)
                m = m - 12 if m > N('G2') else m
                notes_at(s, 'bass', [(B(bar), m, 2.6)], band.upright, 0.95 * g)
            lh = [m - 12 if m > N('A4') else m for m in ch]
            for beat in (1, 2):
                notes_at(s, 'music', [(B(bar, beat), lh, 0.55)], band.stradella_chord, 0.5 * g, pan=-0.15, key='lh')
                if guitar:
                    y = s._memo(('gtr', tuple(ch), beat), lambda ch=ch, beat=beat: band.strum([m - 12 for m in ch], 0.4, beat == 1, 0.009, 0.55, 0.3))
                    s.add('music', B(bar, beat), y, 0.35 * g, pan=0.35)

    def mandolin_arp(bar0, chords, shift=0, g=1.0):
        for i, name in enumerate(chords):
            _, ch = chord_of(name, 5)
            ch = [m + shift for m in ch]
            for beat, m in zip((0, 1, 2), (ch[0], ch[2], ch[1])):
                y = s._memo(('mdl', m), lambda m=m: band.mandolin(m, 0.7, 1.0, m % 4))
                s.add('music', B(bar0 + i, beat), y, 0.22 * g, pan=0.45)

    def tremolo_line(bar0, chords, shift=0, g=1.0):
        """The mandolin's tremolo on the chord's top note, a bar at a time: the sound of an Italian square"""
        for i, name in enumerate(chords):
            _, ch = chord_of(name, 5)
            m = max(ch) + shift
            y = s._memo(('trem', m), lambda m=m: band.tremolo(m, 3 * s.beat, 13.0, 0.6, m))
            s.add('music', B(bar0 + i), y, 0.28 * g, pan=0.4)
            s.add('mrev', B(bar0 + i), y, 0.1 * g)

    def melody(bar0, mel, lines_, shift=0, g=1.0, octave=0):
        """The accordion's right hand playing a vocal melody (written pitch)"""
        for k in lines_:
            notes, _ = melodies.parse(melodies.MEL[mel][k])
            for n in notes:
                for b, d, m in (n if isinstance(n[0], tuple) else (n,)):
                    beat = B(bar0 + 2 * (k - lines_[0])) + b
                    mm = m + shift + octave
                    y = s._memo(('acc', mm, round(d, 3)), lambda mm=mm, d=d: band.accordion([mm], d * s.beat * 0.92, True))
                    s.add('lead', beat, y, 0.42 * g, pan=-0.2)
                    s.add('mrev', beat, y, 0.12 * g)

    def taps(beats, g=1.0):
        for b in beats:
            s.add('drums', b, s._memo('tok', band.tok), 0.8 * g, pan=0.1)

    def tamb(bar0, bars, g=1.0):
        for bar in range(bar0, bar0 + bars):
            for beat in (1, 2):
                s.add('tops', B(bar, beat), s._memo('tamb', band.tambourine), 0.35 * g * (1.0 if beat == 1 else 0.8), pan=0.3)

    # ---------------------------------------------------------- the village: Nonno and forty neighbours
    def village(shift=0):
        """The whole chorus as one block, 16 bars: Nonno's re-sung line, and a crowd made from him and her"""
        def make():
            L = int((16 * 3 * s.beat + 2.0) * SR)
            men, women = np.zeros(L), np.zeros(L)
            for k in range(8):
                y, lead = T.sung('p1.ch', k)
                y = fix(y, lead, melodies.lines('p1.ch')[k], s.beat, 0.6)
                w, wl = T.guide_line('p1.chv', k, s.beat, vib_depth=0.2)[:2]
                for buf, z, ld in ((men, y, lead), (women, w, wl)):
                    i = int((k * 6 * s.beat - ld + 0.5) * SR)
                    z = z[:L - i]
                    buf[i:i + len(z)] += z
            if shift:
                men, women = vox.shift(men, shift), vox.shift(women, shift)
            rng = np.random.default_rng(3)
            crowd_ = np.zeros((2, L + SR))
            parts = [(men, 'm')] * 7 + [(women, 'f')] * 6 + [(vox.shift(men, 12, 'shifted'), 'f')] * 3
            for j, (src, sex) in enumerate(parts):
                z = vox.shift(src, rng.uniform(-0.15, 0.15))
                z = studio.lp(z, rng.uniform(4500, 9000)) * rng.uniform(0.55, 1.0)
                d = int(abs(rng.normal(0, 0.025)) * SR)
                pan = rng.uniform(-0.9, 0.9)
                crowd_[0, d:d + L] += z[:L] * np.cos((pan + 1) * np.pi / 4)
                crowd_[1, d:d + L] += z[:L] * np.sin((pan + 1) * np.pi / 4)
            crowd_ = crowd_[:, :L]
            hall = gb.reverb(crowd_.mean(0), 2.0, 0.03, 6000, seed=31)
            crowd_ = crowd_ / (np.abs(crowd_).max() + 1e-9) * 0.8 + 0.5 * hall
            return natural(men), crowd_
        return s._memo(('village', shift), make)

    def chorus(bar0, lines_=range(8), shift=0, big=False):
        lead, crowd_ = village(shift)
        i0 = int(0.5 * SR)
        a = int(lines_[0] * 6 * s.beat * SR)
        b = int(((lines_[-1] + 1) * 6 * s.beat + 1.2) * SR)
        lead_part = lead[a:a + (b - a) + i0]
        crowd_part = crowd_[:, a:a + (b - a) + i0]
        s.vocal(B(bar0), (lead_part, 0.5), 1.0, 0.0, 0.18, 0.0, processed=True)
        s.vocal(B(bar0), (crowd_part, 0.5), 0.75 if big else 0.55, 0.0, 0.05, 0.0, bus='amb', processed=True)
        for k in lines_:
            cue(s, B(bar0 + 2 * (k - lines_[0])), 'sung', id='p1.ch', k=k, text=T.lines['p1.ch']['lyric'][k])
        nb = 2 * len(lines_)
        chords = (P_CHORUS * 2)[2 * lines_[0]:2 * lines_[0] + nb]
        waltz(bar0, chords, shift, 1.1 if big else 1.0)
        melody(bar0, 'p1.ch', list(lines_), shift, 0.8 if big else 0.6)
        tremolo_line(bar0, chords, shift, 1.0 if big else 0.8)
        tamb(bar0, nb, 1.2 if big else 0.9)
        for k in lines_:                                          # the hammer, on "tap, tap, tap"
            if k == 0:
                taps([B(bar0 + 2 * (k - lines_[0]), x) for x in (0, 1, 2)], 1.0)
            if k == 6:
                taps([B(bar0 + 2 * (k - lines_[0]), 0)], 0.9)

    def verse(bar0, id_, n_lines, lines_from=0):
        for k in range(n_lines):
            sung_line(s, B(bar0 + 2 * k), id_, lines_from + k, 1.0, 0.16)

    # ---------------------------------------------------------- the song
    tag(s, 0.0)
    melody(0, 'p1.ch', [0, 1], 0, 0.75)                          # the intro: the chorus tune on the accordion
    waltz(0, ['C', 'C', 'G7', 'G', 'C', 'C'], 0, 0.8, guitar=False)
    tremolo_line(2, ['G7', 'G', 'C', 'C'], 0, 0.6)
    say(s, B(1, 2), 'p1.intro.0', 1.0, 0.12)

    verse(6, 'p1.v1', 4)
    waltz(6, P_VERSE)
    mandolin_arp(6, P_VERSE, 0, 0.8)

    chorus(14)

    verse(30, 'p1.v2', 8)
    waltz(30, P_VERSE * 2)
    mandolin_arp(30, P_VERSE * 2, 0, 1.0)
    tamb(38, 8, 0.6)

    chorus(46, range(4))

    verse(54, 'p1.v3', 8)
    waltz(54, P_VERSE * 2)
    mandolin_arp(54, P_VERSE * 2, 0, 0.9)
    taps([B(64, x) for x in (0, 1, 2)], 0.9)                     # "tap, tap, tap, as only he can"
    s.mutes.append((('bass', 'music', 'lead', 'tops', 'drums', 'mrev'), B(69, 2.5), B(73)))   # "if it sounds hollow..."
    say(s, B(70, 0.5), 'p1.v3s.0', 1.0, 0.25)                    # "...they scratch off the name."
    say(s, B(71, 2.0), 'p1.v3s.1', 0.95, 0.2)                    # "We don't talk about it."

    for i, name in enumerate(P_BRIDGE):                          # the bridge: quiet, the tremolo and the reeds
        r, ch = chord_of(name)
        notes_at(s, 'music', [(B(73 + i), ch, 2.9)], lambda m, d: band.accordion(list(m), d, True, swell=0.3), 0.5, verb=0.3, key='accpad')
        notes_at(s, 'bass', [(B(73 + i), r - 12 if r > N('G2') else r, 2.6)], band.upright, 0.6)
    tremolo_line(73, P_BRIDGE, 0, 0.9)
    say(s, B(73, 0.5), 'p1.br.0', 1.0, 0.15)
    say(s, B(78, 0.5), 'p1.br.1', 1.0, 0.15)

    chorus(82, range(8), 2, big=True)                            # up a whole step, everybody

    r, ch = chord_of('D')                                        # the end: one long chord, then salute
    notes_at(s, 'music', [(B(98), [m + 2 for m in chord_of('C')[1]], 6)], lambda m, d: band.accordion(list(m), d, True), 0.7, verb=0.4, key='accend')
    notes_at(s, 'bass', [(B(98), N('D2'), 5)], band.upright, 0.9)
    y = s._memo('trem_end', lambda: band.tremolo(N('F#5'), 6 * s.beat, 13.0, 0.6, 5))
    s.add('music', B(98), y, 0.3, pan=0.4)
    gang(s, B(99, 1), 4, 1.0, seed=4)                            # SALUTE!
    s.add('fx', B(99, 2.2), s._memo('clink', band.clink), 0.5, pan=0.2)
    s.add('fx', B(99, 2.35), s._memo('clink', band.clink), 0.35, pan=-0.3)
    say(s, B(100, 1), 'p1.out.0', 1.0, 0.25)                     # Nonno: "Salute!" and a laugh

    cfg = dict(levels=dict(bass=-17.0, music=-20.5, lead=-22.0, tops=-29.0, drums=-23.0, vox=-14.0, amb=-19.0, fx=-25.0),
               music_eq=(('hp', 120), ('peak', 300, 1.0, -1.5)), music_mono=150, bass_mono=120,
               verb=dict(seconds=1.6, pre=0.03, rel=-14, eq=(('hp', 250), ('lp', 6000))),
               mverb=dict(seconds=1.8, rel=-12, eq=(('hp', 250), ('lp', 7000))),
               master=dict(lufs=-11.0, clip_db=1.0))
    return s, cfg, '01 Parmigiano (Nonno\'s Waltz)'


# ================================================================== 2 · Roquefort (Down Into the Stone)
R_MAP = [('The legend', 0), ('Verse 1', 6), ('Chorus', 10), ('Verse 2', 14), ('Verse 3', 18), ('Chorus 2', 22), ('Bridge', 26),
         ('History', 30), ('The shepherd', 34), ('Chorus 3', 36), ('Outro', 40)]


def roquefort():
    s = song(84, 42, 4)
    s.end = s.time(42 * 4)
    for name, bar in R_MAP:
        s.section(name, bar)
        cue(s, bar * 4, 'section', name=name)
    B = lambda bar, beat=0.0: bar * 4 + beat              # noqa: E731
    sw = lambda b: np.floor(b) + (2 / 3 if abs(b - np.floor(b) - 0.5) < 1e-6 else b - np.floor(b))   # noqa: E731  swung 8ths

    chart = {}
    for bar, name in enumerate(['Dm', 'Dm', 'Gm', 'A7', 'Dm', 'A7'] + ['Dm', 'Gm', 'A7', 'Dm'] * 5 + ['Bb', 'Gm', 'A7', 'Dm'] +
                               ['Dm', 'Gm', 'Bb', 'A7'] + ['Dm', 'A7'] + ['Dm', 'Gm', 'A7', 'Dm'] + ['Dm', 'Dm']):
        chart[bar] = name

    def bassline(bar0, bars, walk=False, g=1.0):
        for bar in range(bar0, bar0 + bars):
            r, ch = chord_of(chart[bar])
            r = r - 12 if r > N('E2') else r
            if walk:
                nxt = chord_of(chart.get(bar + 1, 'Dm'))[0]
                nxt = nxt - 12 if nxt > N('E2') else nxt
                third = ch[1] - ch[0]
                line = [r, r + third, r + 7, nxt + (1 if nxt < r + 7 else -1)]
                ev = [(B(bar, j), m, 0.95) for j, m in enumerate(line)]
            else:
                ev = [(B(bar), r, 1.9), (B(bar, 2), r + 7 - 12 if r + 7 > N('A2') else r + 7, 1.9)]
            notes_at(s, 'bass', ev, band.upright, 0.95 * g)

    def brushes(bar0, bars, ride=False, g=1.0):
        y = band.brush_sweep(bars * 4 * s.beat, s.beat)
        s.add('drums', B(bar0), y, 0.55 * g, pan=-0.1)
        for bar in range(bar0, bar0 + bars):
            for beat in (1, 3):
                s.add('drums', B(bar, beat), s._memo('btap', band.brush_tap), 0.45 * g, pan=0.05)
            s.add('kick', B(bar), s._memo('skick', band.soft_kick), 0.6 * g)
            if ride:
                for b in (0, 1, 1.5, 2, 3, 3.5):
                    s.add('tops', sw(B(bar, b)), s._memo('bride', band.brush_ride), (0.32 if b % 1 == 0 else 0.22) * g, pan=0.35)

    def piano(bar0, bars, g=1.0):
        for bar in range(bar0, bar0 + bars):
            r, ch = chord_of(chart[bar])
            voicing = [m for m in ch] + ([ch[0] + 12] if len(ch) == 3 else [])
            for b, d, v in ((0, 1.5, 0.8), (1.5, 0.4, 0.5)):
                for m in voicing:
                    y = s._memo(('pno', m, d), lambda m=m, d=d: h.piano(m, d * s.beat, 0.6))
                    s.add('music', sw(B(bar, b)), y, 0.22 * g * v, pan=0.15)
                    s.add('mrev', sw(B(bar, b)), y, 0.08 * g * v)

    def trumpet(phrases, g=1.0):
        """phrases: [(bar, beat, 'D5:1 F5:.5 ...')]: the muted trumpet's fills"""
        ev = []
        for bar, beat, line in phrases:
            notes, _ = melodies.parse(line)
            for n in notes:
                b, d, m = n
                ev.append((sw(B(bar, beat + b)), m, d * 0.95))
        y = band.muted_trumpet(ev, s.beat, s.n, 1.0)
        s.add('lead', 0, y, 0.5 * g, pan=-0.25)
        s.add('mrev', 0, y, 0.25 * g)

    def drips(bar0, bar1, rate=0.6, seed=0):
        rng = np.random.default_rng(seed)
        t = B(bar0)
        while t < B(bar1):
            f = rng.uniform(900, 2400)
            y = s._memo(('drip', int(f / 50)), lambda f=f: band.drip(f))
            s.add('fx', t, y, rng.uniform(0.2, 0.5), pan=rng.uniform(-0.8, 0.8))
            t += rng.exponential(1 / rate) * 2

    # ---------------------------------------------------------- the legend
    tag(s, 0.0)
    drips(0, 42, 0.5, 1)
    bassline(0, 6, False, 0.8)
    brushes(2, 4, False, 0.6)
    piano(2, 4, 0.7)
    say(s, B(0, 3), 'r2.legend.0', 1.0, 0.35)
    say(s, B(4, 0), 'r2.legend.1', 1.0, 0.35)
    say(s, B(5, 0), 'r2.legend.2', 1.0, 0.35)

    def spoken_verse(bar0, id_):
        for k in range(4):
            say(s, B(bar0 + k), f'{id_}.{k}', 1.0, 0.3, most=2.75)

    def chorus(bar0, g=1.0, fills=True):
        for k in range(4):
            sung_line(s, B(bar0 + k), 'r2.ch', k, 1.0, 0.3, 0.0, strength=0.75, dbl=0.25)
        bassline(bar0, 4, True, g)
        brushes(bar0, 4, True, g)
        piano(bar0, 4, g)
        if fills:
            trumpet([(bar0, 3, 'A4:.5 D5:.5'), (bar0 + 1, 3, 'D5:.5 C5:.5'), (bar0 + 2, 3, 'E5:.5 C#5:.5'), (bar0 + 3, 2.5, 'F5:.5 E5:.5 D5:1')], 0.9)

    spoken_verse(6, 'r2.v1')
    bassline(6, 4)
    brushes(6, 4)
    piano(6, 4, 0.8)

    chorus(10)

    spoken_verse(14, 'r2.v2')
    bassline(14, 4)
    brushes(14, 4)
    piano(14, 4, 0.8)
    spoken_verse(18, 'r2.v3')
    bassline(18, 4)
    brushes(18, 4, True, 0.9)
    piano(18, 4, 0.8)
    trumpet([(19, 2.5, 'A4:.5 Bb4:.5 A4:1'), (21, 2.5, 'D5:.5 C#5:.5 A4:1')], 0.7)

    chorus(22)

    for k in range(4):                                             # the bridge: sung, the drums down to the sweep
        sung_line(s, B(26 + k), 'r2.br', k, 1.0, 0.35, 0.0, strength=0.75, dbl=0.2)
    bassline(26, 4, False, 0.9)
    s.add('drums', B(26), band.brush_sweep(16 * s.beat, s.beat), 0.5)
    piano(26, 4, 0.9)

    bassline(30, 4, False, 0.8)                                    # history, spoken
    brushes(30, 4, False, 0.7)
    piano(30, 4, 0.7)
    say(s, B(30, 0.5), 'r2.hist.0', 1.0, 0.3)
    say(s, B(32, 0.5), 'r2.hist.1', 1.0, 0.3)

    for bar in (34, 35):                                           # the punchline: stop time
        r, ch = chord_of(chart[bar])
        notes_at(s, 'bass', [(B(bar), r - 12 if r > N('E2') else r, 1.5)], band.upright, 0.9)
        for m in ch:
            y = s._memo(('pno', m, 1.5), lambda m=m: h.piano(m, 1.5 * s.beat, 0.6))
            s.add('music', B(bar), y, 0.22, pan=0.15)
        s.add('drums', B(bar), s._memo('btap', band.brush_tap), 0.5)
    say(s, B(34, 1), 'r2.end.0', 1.0, 0.35)
    say(s, B(35, 2), 'r2.end.1', 1.0, 0.4)

    chorus(36, 1.05)
    trumpet([(36, 0, 'r:3 F5:.5 A5:.5'), (37, 0, 'Bb5:1.5 A5:.5 G5:1 r:1'), (38, 0, 'E5:1 F5:.5 G5:.5 A5:2'), (39, 0, 'D5:3')], 0.8)
    bassline(40, 2, False, 0.7)
    notes_at(s, 'music', [(B(40), chord_of('Dm')[1] + [N('D5')], 7)], lambda m, d: sum(h.piano(x, d, 0.5) for x in m) / 4, 0.4, verb=0.5, key='pend')

    cfg = dict(levels=dict(kick=-26.0, drums=-24.0, tops=-29.0, bass=-17.0, music=-21.0, lead=-21.0, vox=-14.0, fx=-27.0),
               drums_eq=(('hp', 150),), drums_comp=(-26, 2, 10, 120, 0.2), music_eq=(('hp', 110),),
               verb=dict(seconds=4.6, pre=0.045, rel=-9, eq=(('hp', 220), ('lp', 3600))),
               mverb=dict(seconds=4.2, rel=-10, eq=(('hp', 220), ('lp', 3800))),
               master=dict(lufs=-12.0, clip_db=1.0))
    return s, cfg, '02 Roquefort (Down Into the Stone)'


# ================================================================== 3 · Epoisses (Wash It)
E_MAP = [('Intro', 0), ('Verse 1', 4), ('Hook', 10), ('Verse 2', 14), ('Hook 2', 20), ('Verse 3', 24), ('Breakdown', 30),
         ('Hook 3', 38), ('Outro', 46)]


def epoisses():
    s = song(96, 48, 4)
    s.end = s.time(48 * 4)
    for name, bar in E_MAP:
        s.section(name, bar)
        cue(s, bar * 4, 'section', name=name)
    B = lambda bar, beat=0.0: bar * 4 + beat              # noqa: E731
    k = h.kit('soft')
    kick = studio.kick(55, decay=0.22, click=0.3, knock=0.5, drive=1.7)
    snare = studio.snare(230, 0.05, 0.12, 1800, 11000, crack=0.6, mix=0.55, drive=1.6)
    ghost = studio.snare(230, 0.04, 0.06, 2500, 9000, crack=0.2, mix=0.5, drive=1.1)

    def drums(bar0, bars, g=1.0, full=True):
        parts = [(kick, 'x.....x...x.x...', 1.0 * g, 0, 'kick'), (snare, '....x.......x...', 0.9 * g, 0.0, None),
                 (ghost, '.......o.o....o.', 0.5 * g, 0.05, None)]
        if full:
            parts += [(k['hat'], 'XxoxXxoxXxoxXxox', 0.42 * g, 0.25, None, 'tops'), (k['ohat'], '..............x.', 0.3 * g, -0.2, None, 'tops')]
        s.kit(bar0, bars, parts)

    # the slap line: E minor bar then A7 bar; (step, kind, note): T thumb, P pop, D dead
    EM = [(0, 'T', 'E1'), (3, 'P', 'E2'), (4, 'D', 'E1'), (6, 'T', 'E1'), (7, 'P', 'D2'), (8, 'T', 'G1'), (10, 'D', 'G1'),
          (11, 'P', 'G2'), (12, 'T', 'A1'), (14, 'T', 'B1'), (15, 'P', 'D3')]
    A7 = [(0, 'T', 'A1'), (3, 'P', 'A2'), (4, 'D', 'A1'), (6, 'T', 'A1'), (7, 'P', 'G2'), (8, 'T', 'C#2'), (10, 'D', 'C#2'),
          (11, 'P', 'E2'), (12, 'T', 'D2'), (14, 'T', 'B1'), (15, 'P', 'G2')]

    def slapline(bar0, bars, vamp=('EM', 'A7'), g=1.0):
        for bar in range(bar0, bar0 + bars):
            pat = EM if vamp[(bar - bar0) % len(vamp)] == 'EM' else A7
            for st, kind, nm in pat:
                m = N(nm)
                kk = {'T': 'thumb', 'P': 'pop', 'D': 'dead'}[kind]
                y = s._memo(('slap', m, kk), lambda m=m, kk=kk: band.slap(m, 0.22 if kk != 'thumb' else 0.3, kk))
                s.add('bass', B(bar, st / 4), y, (0.9 if kind == 'T' else 0.6 if kind == 'P' else 0.5) * g)

    VO = {'EM': [52, 55, 59, 62, 66], 'A7': [45, 52, 55, 61, 66]}    # Em9 and A13 shapes on the guitar

    def guitar(bar0, bars, vamp=('EM', 'A7'), g=1.0):
        """Chicken scratch: muted 16ths, a chord on the and of one and the and of three, all through the wah"""
        L = int((bars * 4 * s.beat + 1.0) * SR)
        buf = np.zeros(L)
        for i in range(bars):
            ch = VO[vamp[i % len(vamp)]]
            for st in range(16):
                t = int(((i * 4 + st / 4) * s.beat) * SR)
                if st in (2, 10):
                    y = s._memo(('fchord', tuple(ch), st % 4), lambda ch=ch: band.strum(ch, 0.18, True, 0.006, 0.8, 0.2))
                    v = 0.9
                elif st in (6, 14):
                    y = s._memo(('fchord_u', tuple(ch)), lambda ch=ch: band.strum(ch, 0.12, False, 0.005, 0.8, 0.35))
                    v = 0.6
                else:
                    y = s._memo(('chick', st % 2), lambda: band.scratch(0.05, 1.0, 0))
                    v = 0.5 if st % 2 else 0.35
                buf[t:t + len(y)] += y[:L - t] * v
        w = band.autowah(buf, 2, 110, 350, 2600)
        s.add('music', B(bar0), gb.widen(w, 11, 0.6), 0.55 * g)

    def stabs(bar0, bars, g=1.0):
        for bar in range(bar0, bar0 + bars):
            ch = [64, 67, 71, 74] if (bar - bar0) % 2 == 0 else [61, 64, 67, 69]
            y = s._memo(('hstab', tuple(ch)), lambda ch=ch: h.horns(ch, 0.28 * s.beat * 2))
            s.add('lead', B(bar, 3.5), y, 0.55 * g)
            s.add('mrev', B(bar, 3.5), y.mean(0), 0.15 * g)

    def keys(bar0, bars, g=1.0):
        for bar in range(bar0, bar0 + bars):
            ch = [55, 59, 62, 66] if (bar - bar0) % 2 == 0 else [55, 61, 64, 66]
            y = s._memo(('rh', tuple(ch)), lambda ch=ch: h.rhodes(ch, 4 * s.beat))
            s.add('music', B(bar), y, 0.32 * g)

    def rap(bar0, id_, lines_=4):
        """A verse: a line every bar and a half (six beats), so every line keeps the pace it was said at"""
        for kk in range(lines_):
            say(s, B(bar0) + 6 * kk, f'{id_}.{kk}', 1.0, 0.08, 0.0, most=3.6, chain=lambda y: vox.chain(y, 2.5, 3.0, 4, 1.3, 100))

    def hook(bar0, big=False):
        for kk in range(4):
            sung_line(s, B(bar0 + kk), 'e3.hook', kk, 1.0, 0.18, 0.12, strength=0.8, dbl=0.4,
                      chain=lambda y: vox.chain(y, 3.0, 2.5, 4, 1.3, 140))
            sung_line(s, B(bar0 + kk), 'e3.hookb', kk, 0.6, 0.1, 0.0, strength=0.8, pan=0.0,
                      chain=lambda y: vox.chain(y, 1.5, 2.0, 4, 1.3, 90))
        if big:                                              # the crowd shouts along: WASH IT! WASH IT!
            gang(s, B(bar0), 7, 0.55, seed=7, n=14)
            gang(s, B(bar0, 1), 7, 0.55, seed=8, n=14)
        stabs(bar0, 4, 1.15 if big else 1.0)

    # ---------------------------------------------------------- the song
    tag(s, 0.0)
    fan = h.horns([52, 59, 64, 67], 1.5 * s.beat)                   # the fanfare
    for b, ch in ((0, [52, 59, 64, 67]), (1.5, [54, 61, 66, 69]), (3, [55, 62, 67, 71])):
        y = s._memo(('fan', tuple(ch)), lambda ch=ch: h.horns(ch, 1.2 * s.beat))
        s.add('lead', B(0, b), y, 0.7)
    del fan
    slapline(1, 3, g=0.8)
    guitar(1, 3, g=0.8)
    say(s, B(1, 0), 'e3.intro.0', 1.0, 0.12, chain=lambda y: vox.chain(y, 2.5, 3.0, 4, 1.3, 100))
    say(s, B(3, 1), 'e3.intro.1', 1.1, 0.2, 0.1, chain=lambda y: vox.chain(y, 2.5, 3.0, 4, 1.3, 100))
    gang(s, B(3, 2.8), 6, 0.7, seed=6, n=14)                        # EW!
    s.add('fx', B(4), s._memo('crash', studio.crash), 0.5)

    drums(4, 26)
    slapline(4, 26)
    guitar(4, 26)
    keys(10, 4, 0.8)
    rap(4, 'e3.v1')
    hook(10)
    rap(14, 'e3.v2')
    hook(20)
    rap(24, 'e3.v3')
    keys(20, 10, 0.8)
    say(s, B(29, 3), 'e3.adlib.0', 0.9, 0.15)                       # Ow!

    drums(30, 8, 0.8, full=False)                                   # the breakdown: drums, bass, the wah alone
    s.kit(30, 8, [(k['hat'], 'x.x.x.x.x.x.x.x.', 0.3, 0.25, None, 'tops')])
    slapline(30, 8, ('EM',), 0.85)
    guitar(34, 4, ('EM',), 0.7)
    keys(30, 8, 0.9)
    chain_b = lambda y: vox.chain(y, 2.0, 2.0, 3, 1.1, 90)         # noqa: E731
    say(s, B(30, 0.5), 'e3.break.0', 1.0, 0.15, chain=chain_b)
    say(s, B(31, 3.0), 'e3.break.1', 1.0, 0.15, chain=chain_b)
    say(s, B(34, 0.5), 'e3.break.2', 1.0, 0.15, chain=chain_b)
    say(s, B(35, 1.0), 'e3.break.3', 1.0, 0.15, chain=chain_b)
    say(s, B(35, 3.0), 'e3.break.4', 1.0, 0.3, chain=chain_b)
    say(s, B(36, 2.0), 'e3.break.5', 1.0, 0.15, chain=chain_b)
    say(s, B(37, 2.5), 'e3.adlib.1', 0.85, 0.15)                    # Smell that!
    s.add('fx', B(37), studio.white_riser(4 * s.beat), 0.5)

    drums(38, 8, 1.05)
    slapline(38, 8)
    guitar(38, 8)
    keys(38, 8, 0.8)
    hook(38, True)
    hook(42, True)
    s.add('fx', B(38), s._memo('crash', studio.crash), 0.55)

    y = h.horns([64, 67, 71, 76], 3 * s.beat)                       # the end: a last hit
    s.add('lead', B(46), y, 0.8)
    s.add('kick', B(46), kick, 1.0)
    s.kicks.append(s.time(B(46)))
    s.add('bass', B(46), band.slap(N('E1'), 1.2, 'thumb'), 0.9)
    s.add('fx', B(46), s._memo('crash', studio.crash), 0.6)
    say(s, B(46, 2), 'e3.adlib.2', 1.0, 0.25, 0.1)                  # Somebody open a window!

    cfg = dict(levels=dict(kick=-14.5, drums=-18.5, tops=-26.0, bass=-15.5, music=-20.0, lead=-20.0, vox=-11.5, fx=-25.0),
               sc=dict(depth=3.0, release=0.1, buses=dict(bass=0.6, music=0.3)),
               bass_mono=140, verb=dict(seconds=1.4, pre=0.02, rel=-15, eq=(('hp', 300), ('lp', 6000))),
               master=dict(lufs=-9.5, clip_db=2.0, target=dict(sub=3.0, bass=4.0, lowmid=-0.5, upmid=-3.5, air=-7.5)))
    return s, cfg, '03 Epoisses (Wash It)'


# ================================================================== 4 · Burrata (Pull Me Apart)
I_MAP = [('Intro', 0), ('Verse 1', 8), ('Pre-chorus', 16), ('Chorus', 20), ('Verse 2', 28), ('Pre-chorus 2', 36), ('Chorus 2', 40),
         ('Bridge', 48), ('Chorus 3', 58), ('Outro', 66)]
I_CH = ['Am', 'F', 'C', 'G']


def burrata():
    s = song(120, 70, 4)
    s.end = s.time(70 * 4)
    for name, bar in I_MAP:
        s.section(name, bar)
        cue(s, bar * 4, 'section', name=name)
    B = lambda bar, beat=0.0: bar * 4 + beat              # noqa: E731
    kick = studio.kick(50, decay=0.25, click=0.4, knock=0.45, drive=1.8)
    snare = studio.snare(200, 0.06, 0.16, 1300, 11000, crack=0.5, mix=0.6, drive=1.5)
    clap = studio.clap(4, tail=0.18, f=1200)
    hat, ohat = studio.hat(0.03, tone=0.5), studio.hat(0.18, True, tone=0.5)

    def drums(bar0, bars, g=1.0, kick_on=True):
        parts = [(snare, '....x.......x...', 0.75 * g, 0, None), (clap, '....x.......x...', 0.7 * g, 0.1, None),
                 (hat, 'x.xxx.xxx.xxx.xx', 0.35 * g, 0.3, None, 'tops'), (ohat, '..x...x...x...x.', 0.28 * g, -0.25, None, 'tops')]
        if kick_on:
            parts.insert(0, (kick, 'x...x...x...x...', 1.0, 0, 'kick'))
        s.kit(bar0, bars, parts)

    def fill(bar):
        for j, f in enumerate((240, 200, 165, 135)):
            y = s._memo(('simm', f), lambda f=f: band.simmons(f, 0.45))
            s.add('drums', B(bar, 2 + j * 0.5), y, 0.55, pan=0.5 - j * 0.33)

    def bassline(bar0, bars, g=1.0, cut=900):
        for bar in range(bar0, bar0 + bars):
            r = chord_of(I_CH[bar % 4])[0]
            r = r - 12 if r > N('C2') else r
            for j in range(8):
                m = r + (12 if j % 2 else 0)
                y = s._memo(('ob', m, cut), lambda m=m: band.octave_bass(m, 0.23, cut))
                s.add('bass', B(bar, j * 0.5), y, (0.95 if j % 2 == 0 else 0.8) * g)

    def stabs(bar0, bars, g=1.0):
        for bar in range(bar0, bar0 + bars):
            _, ch = chord_of(I_CH[bar % 4], 4)
            for j in (0.5, 1.5, 2.5, 3.5):
                y = s._memo(('pstab', tuple(ch)), lambda ch=ch: band.poly(ch, 0.18, 4200, release=0.15))
                s.add('music', B(bar, j), y, 0.38 * g)

    def pads(bar0, bars, g=1.0):
        for bar in range(bar0, bar0 + bars):
            _, ch = chord_of(I_CH[bar % 4], 4)
            y = s._memo(('ppad', tuple(ch)), lambda ch=ch: band.poly(ch + [ch[0] + 12], 4 * s.beat, 2600, 0.08, 0.5, 0.012, 4, 1.5, 0.7))
            s.add('music', B(bar), y, 0.3 * g)
            s.add('mrev', B(bar), y.mean(0), 0.1 * g)

    def arp(bar0, bars, g=1.0, cut=2600):
        for bar in range(bar0, bar0 + bars):
            _, ch = chord_of(I_CH[bar % 4], 5)
            seq = [ch[0], ch[1], ch[2], ch[0] + 12]
            for j in range(16):
                m = seq[j % 4]
                y = s._memo(('arp', m, cut), lambda m=m: band.arp_note(m, 0.12, cut))
                s.add('music', B(bar, j / 4), y, 0.2 * g, pan=0.5 * np.sin(j * 0.7))
                s.add('mrev', B(bar, j / 4 + 0.75), y, 0.06 * g)

    RIFF = 'A4:.5 C5:.5 E5:.5 A5:1 G5:.5 E5:.5 D5:.5 | C5:.5 D5:.5 E5:1 C5:1 A4:1 | G4:.5 A4:.5 C5:.5 E5:1 D5:.5 C5:.5 B4:.5 | B4:1 C5:1 D5:1 r:1'

    def riff(bar0, g=1.0):
        ev, beat = [], B(bar0)
        for part in RIFF.split('|'):
            notes, ln = melodies.parse(part)
            ev += [(beat + b, m, d * 0.9) for b, d, m in notes]
            beat += 4
        y = studio.glide_line(ev, s.beat, s.n, glide=0.04, vib=0.15, vib_hz=5.5, voices=((1, -6, -0.3), (0, 6, 0.3)), cutoff=5200, drive=1.6)
        s.add('lead', 0, y, 0.5 * g)
        s.add('mrev', 0, y.mean(0), 0.15 * g)

    def vocoder_word(bar, beat, g=1.0):
        """Her "Burrata." through the vocoder, played on an A minor chord"""
        def make():
            x = T.clip('b4.brh.4', 0.03, 0.2)
            L = len(x) + int(0.3 * SR)
            car = sum(gb.voice('saw', m, L / SR, 3, 0.006)[:L] for m in (57, 60, 64, 69)) / 4
            y = h.vocoder(x, car, sib=0.25)
            return studio.eq(y, ('hp', 200), ('peak', 1500, 1.0, 3.0)), onset(x)
        y, lead = s._memo('vocoder', make)
        s.vocal(B(bar, beat), (gb.widen(y, 12, 0.6), lead), 0.8 * g, 0.0, 0.2, 0.25, processed=True)
        cue(s, B(bar, beat), 'vocoder', text='BURRATA', dur=round(len(y) / SR - lead, 2))

    duet = lambda y: vox.chain(y, 3.5, 2.5, 4, 1.3, 120)       # noqa: E731  the Italo vocal: bright, pressed, doubled

    # ---------------------------------------------------------- the song
    tag(s, 0.0)
    arp(0, 8, 0.8)
    s.sweeps.append(('music', 0, B(4), 300, 12000, 'lp'))
    bassline(0, 8, 0.8, 600)
    drums(4, 4, 0.9)
    riff(4, 0.9)
    say(s, B(1), 'b4.intro.0', 1.0, 0.15, chain=duet)
    say(s, B(2, 2), 'b4.introh.0', 1.0, 0.15, chain=duet)
    say(s, B(3, 2), 'b4.intro2.0', 1.0, 0.2, chain=duet)
    fill(7)

    def verse(bar0, id_):
        for kk in range(4):
            sung_line(s, B(bar0 + 2 * kk), id_, kk, 1.0, 0.15, 0.15, strength=0.85, dbl=0.4, chain=duet)
        drums(bar0, 8)
        bassline(bar0, 8)
        stabs(bar0, 8, 0.8)
        arp(bar0, 8, 0.5)

    def pre(bar0):
        for kk in range(4):
            sung_line(s, B(bar0 + kk), 'b4.pre', kk, 1.0, 0.2, 0.2, strength=0.85, dbl=0.4, chain=duet)
        drums(bar0, 4, 0.9)
        bassline(bar0, 4)
        pads(bar0, 4, 0.9)
        s.add('fx', B(bar0), studio.white_riser(16 * s.beat), 0.45)
        fill(bar0 + 3)

    def chorus(bar0, big=False):
        for kk in range(4):
            sung_line(s, B(bar0 + 2 * kk), 'b4.ch', kk, 1.0, 0.18, 0.18, strength=0.85, dbl=0.45, chain=duet)
            sung_line(s, B(bar0 + 2 * kk), 'b4.chm', kk, 0.75, 0.15, 0.1, strength=0.85, dbl=0.3, chain=duet)
        drums(bar0, 8, 1.05)
        bassline(bar0, 8)
        pads(bar0, 8)
        arp(bar0, 8, 0.7)
        s.add('fx', B(bar0), s._memo('crash', studio.crash), 0.55)
        if big:
            riff(bar0, 0.7)
            riff(bar0 + 4, 0.7)
            vocoder_word(bar0 + 3, 2.5)
            vocoder_word(bar0 + 7, 2.5)

    verse(8, 'b4.v1')
    say(s, B(15, 2), 'b4.five.0', 0.75, 0.2, 0.2, chain=duet)       # her answer, over his last word
    pre(16)
    chorus(20)
    verse(28, 'b4.v2')
    pre(36)
    chorus(40)

    # the bridge: bass, claps and pads, the two of them talking
    bassline(48, 10, 0.8, 500)
    drums(48, 10, 0.7, kick_on=False)
    pads(48, 10, 1.0)
    s.sweeps.append(('music', B(48), B(58), 900, 9000, 'lp'))
    for bar, beat, id_ in ((48, 0.5, 'b4.brm.0'), (50, 0, 'b4.brh.0'), (51, 3, 'b4.rags.0'), (53, 0, 'b4.brm.1'),
                           (54, 0, 'b4.brh.1'), (55, 0, 'b4.brm.2'), (55, 3, 'b4.brh.2'), (56, 2, 'b4.brh.3')):
        say(s, B(bar, beat), id_, 1.0, 0.2, 0.1, chain=duet)
    fill(57)
    say(s, B(57, 2), 'b4.brm.3', 1.0, 0.25, 0.2, chain=duet)       # Mangia!

    chorus(58, True)
    riff(66, 1.0)                                                  # the outro: the riff, the vocoder, ciao
    drums(66, 4, 1.0)
    bassline(66, 4)
    arp(66, 4, 0.7)
    vocoder_word(67, 0)
    vocoder_word(69, 0)
    say(s, B(69, 2.5), 'b4.brm.4', 1.0, 0.3, 0.2, chain=duet)      # Ciao!

    cfg = dict(levels=dict(kick=-13.5, drums=-18.5, tops=-25.0, bass=-16.0, music=-20.0, lead=-20.5, vox=-11.5, fx=-24.0),
               sc=dict(depth=4.0, release=0.12, buses=dict(bass=0.8, music=0.5, mverb=0.5)),
               verb=dict(seconds=1.6, pre=0.02, rel=-13, eq=(('hp', 300), ('lp', 7000))),
               dly=dict(beats=0.75, fb=0.35, rel=-16, eq=(('hp', 500), ('lp', 5000))),
               master=dict(lufs=-9.0, clip_db=2.5, target=dict(sub=4.0, bass=4.0, lowmid=-0.5, upmid=-3.5, air=-7.0)))
    return s, cfg, '04 Burrata (Pull Me Apart)'


# ================================================================== 5 · Mimolette (Let the Mites In)
M_MAP = [('Intro', 0), ('Verse 1', 4), ('Chorus', 12), ('Verse 2', 22), ('Bugs', 30), ('Chorus 2', 32), ('The facts', 42),
         ('Verse 3', 60), ('Chorus 3', 68), ('Goodnight', 78)]
M_CH = ['A', 'E', 'F#m', 'D']


def mimolette():
    s = song(152, 80, 4)
    s.end = s.time(80 * 4)
    for name, bar in M_MAP:
        s.section(name, bar)
        cue(s, bar * 4, 'section', name=name)
    B = lambda bar, beat=0.0: bar * 4 + beat              # noqa: E731
    kick = studio.kick(52, decay=0.18, click=0.45, knock=0.5, drive=1.8)
    snare = studio.snare(210, 0.05, 0.14, 1600, 12000, crack=0.8, mix=0.62, drive=1.8)
    hat = studio.hat(0.025, tone=0.6)
    tomf = studio.tom(120, 0.2)

    def drums(bar0, bars, g=1.0):
        s.kit(bar0, bars, [(kick, 'x.......x.x.....', 1.0, 0, 'kick'), (snare, '....x.......x...', 0.9 * g, 0, None),
                           (hat, 'x.x.x.x.x.x.x.x.', 0.4 * g, 0.3, None, 'tops')])

    def fill(bar):
        for j in range(4):
            s.add('drums', B(bar, 2 + j * 0.5), snare if j < 2 else tomf, 0.5 + 0.1 * j)

    def bass(bar0, bars, g=1.0):
        for bar in range(bar0, bar0 + bars):
            r = chord_of(M_CH[bar % 4])[0]
            r = r + 12 if r < N('D2') else r
            for j in range(8):
                y = s._memo(('pb', r, j % 2), lambda r=r, j=j: band.picked_bass(r, 0.18, 1.0 if j % 2 == 0 else 0.8, 0.5, j % 2))
                s.add('bass', B(bar, j * 0.5), y, 0.9 * g)

    def guitar(bar0, bars, g=1.0):
        """Jittery: staccato off-beat chords, palm-muted downbeats, a chorus on it, left and right"""
        for bar in range(bar0, bar0 + bars):
            _, ch = chord_of(M_CH[bar % 4], 4)
            shape = [ch[0] - 12, ch[2] - 12, ch[0], ch[1]]
            for j in range(8):
                off = j % 2 == 1
                y = s._memo(('jgtr', tuple(shape), off), lambda shape=shape, off=off: band.strum(shape, 0.09 if off else 0.06, True, 0.004, 0.85, 0.2 if off else 0.7))
                s.add('music', B(bar, j * 0.5), y, (0.5 if off else 0.25) * g, pan=0.55 if off else -0.55)

    RIFF = ['E5:.5 C#5:.5 A4:.5 C#5:.5 E5:1 r:1', 'B4:.5 G#4:.5 E4:.5 G#4:.5 B4:1 r:1',
            'C#5:.5 A4:.5 F#4:.5 A4:.5 C#5:1 r:1', 'D5:.5 A4:.5 F#4:.5 A4:.5 D5:.5 E5:.5 F#5:1']

    def organ(bar0, bars, g=1.0, riff=True):
        for bar in range(bar0, bar0 + bars):
            if riff:
                notes, _ = melodies.parse(RIFF[bar % 4])
                for b, d, m in notes:
                    y = s._memo(('org', m, d), lambda m=m, d=d: band.organ([m], d * s.beat * 0.85))
                    s.add('lead', B(bar, b), y, 0.32 * g, pan=-0.2)
            else:
                _, ch = chord_of(M_CH[bar % 4], 4)
                y = s._memo(('orgc', tuple(ch)), lambda ch=ch: band.organ(ch, 3.9 * s.beat, 0.35))
                s.add('music', B(bar), y, 0.3 * g, pan=-0.2)

    robot = lambda y: vox.chain(y, 2.5, 3.0, 5, 1.4, 150)   # noqa: E731

    def robot_line(beat, id_, kk, g=1.0):
        """Her deadpan: the line moved onto its notes (no Voice Changer: the robot is the point)"""
        def make():
            y, lead, _ = T.guide_line(id_, kk, s.beat, vib_depth=0.0, glide=0.025)
            return robot(y), lead
        y, lead = s._memo(('robot', id_, kk), make)
        s.vocal(beat, (y, lead), 1.0 * g, 0.0, 0.08, 0.06, processed=True)
        d = s._memo(('robotdbl', id_, kk), lambda: vox.double(y, 7, (11, 17), 0.4))
        s.vocal(beat, (d, lead), 0.6 * g, processed=True)
        cue(s, beat, 'sung', id=id_, k=kk, text=T.lines[id_]['lyric'][kk])

    def verse(bar0, id_):
        for kk in range(4):
            robot_line(B(bar0 + 2 * kk), id_, kk)
        drums(bar0, 8)
        bass(bar0, 8)
        guitar(bar0, 8)
        organ(bar0, 8, 0.6, riff=False)
        fill(bar0 + 7)

    def chorus(bar0, big=False):
        gang(s, B(bar0), 0, 1.0, seed=bar0, n=20)
        robot_line(B(bar0 + 1), 'm5.ch', 0)
        gang(s, B(bar0 + 2), 0, 1.0, seed=bar0 + 1, n=20)
        robot_line(B(bar0 + 3), 'm5.ch', 1)
        gang(s, B(bar0 + 5), 0, 1.0, seed=bar0 + 2, n=20)
        robot_line(B(bar0 + 6), 'm5.ch', 2)
        robot_line(B(bar0 + 7), 'm5.ch', 3)
        gang(s, B(bar0 + 9), 0, 1.15 if big else 1.0, seed=bar0 + 3, n=24)
        drums(bar0, 10, 1.05)
        bass(bar0, 10)
        guitar(bar0, 10, 1.1)
        organ(bar0, 10, 1.0)
        s.add('fx', B(bar0), s._memo('crash', studio.crash), 0.55)
        fill(bar0 + 9)

    # ---------------------------------------------------------- the song
    organ(0, 4, 0.9)                                    # no producer tag here: she opens it, deadpan
    guitar(2, 2, 0.8)
    say(s, B(0, 2), 'm5.intro.0', 1.0, 0.08, chain=robot)
    say(s, B(1, 2), 'm5.intro.1', 1.0, 0.08, chain=robot)
    say(s, B(2, 3), 'm5.intro.2', 1.0, 0.08, chain=robot)
    fill(3)

    verse(4, 'm5.v1')
    chorus(12)
    verse(22, 'm5.v2')
    s.mutes.append((('drums', 'bass', 'music', 'lead', 'tops'), B(30), B(31, 3)))   # the aside, in silence
    say(s, B(30), 'm5.v2s.0', 1.0, 0.1, chain=robot)
    s.add('drums', B(31, 3), snare, 0.8)
    chorus(32)

    # the facts: deadpan, and the gang answering
    drums(42, 18, 0.8)
    bass(42, 18, 0.9)
    organ(42, 18, 0.5, riff=False)
    for bar, beat, kind, arg in ((42, 0.5, 'say', 'm5.br.0'), (45, 0, 'gang', 1), (46, 0.5, 'say', 'm5.br.1'),
                                  (48, 2, 'say', 'm5.br.2'), (49, 2.5, 'gang', 2), (50, 1.5, 'say', 'm5.br.3'),
                                  (53, 2.5, 'gang', 3), (54, 1.5, 'say', 'm5.br.4'), (56, 0, 'gang', 0), (57, 0, 'say', 'm5.br.5')):
        if kind == 'say':
            say(s, B(bar, beat), arg, 1.0, 0.08, chain=robot)
        else:
            gang(s, B(bar, beat), arg, 0.9, seed=bar, n=16)
    fill(59)

    verse(60, 'm5.v3')
    chorus(68, True)
    drums(78, 1)
    bass(78, 1)
    s.add('fx', B(79), s._memo('crash', studio.crash), 0.5)
    s.add('kick', B(79), kick, 1.0)
    s.kicks.append(s.time(B(79)))
    say(s, B(79, 1), 'm5.out.0', 1.0, 0.15, chain=robot)

    cfg = dict(levels=dict(kick=-14.0, drums=-18.0, tops=-26.0, bass=-16.5, music=-20.5, lead=-21.0, vox=-11.5, fx=-25.0),
               sc=dict(depth=3.0, release=0.1, buses=dict(bass=0.6, music=0.4)),
               verb=dict(seconds=1.1, pre=0.01, rel=-16, eq=(('hp', 400), ('lp', 7000))),
               dly=dict(beats=0.5, fb=0.3, rel=-18, eq=(('hp', 600), ('lp', 5000))),
               master=dict(lufs=-9.5, clip_db=2.0, target=dict(sub=2.0, bass=3.5, lowmid=-0.5, upmid=-3.0, air=-7.0)))
    return s, cfg, '05 Mimolette (Let the Mites In)'


SONGS = {1: parmigiano, 2: roquefort, 3: epoisses, 4: burrata, 5: mimolette}
RANDOM_AT_START = {m: copy.deepcopy(m.RNG.bit_generator.state) for m in (gb, band)}

if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for n in [int(a) for a in sys.argv[2:]] or SONGS:
        render(SONGS[n], out)

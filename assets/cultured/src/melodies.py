"""Every sung line's melody, one note per syllable, written like a lead sheet.

A line is "pitch:beats" tokens, one per syllable in the order of ../vocals.json's "sing" text; "r:beats" is
a rest; "p:b+p:b" is one syllable over several notes. Every line starts on its own beat 0 and the songs
place it. Pitches are written at concert pitch; VOICING says how each voice sings a line (an octave down,
a third under).

1 Parmigiano: C major, 3/4 at 138, two bars (six beats) a line. Nonno sings it an octave down; the village
  sings the chorus where it's written (the women) and an octave down (the men).
2 Roquefort: D minor, 4/4 at 84, a bar a line. Only the chorus and the bridge are sung; the verses are spoken.
3 Epoisses: E minor, 4/4 at 96, a bar a line, funk syncopation. Her on top (the falsetto line), the Baron
  an octave under.
4 Burrata: A minor, 4/4 at 120, two bars a line (the pre-chorus one). Marco sings verse 1, she sings the
  pre-chorus and verse 2, the chorus is both: her on the tune, Marco a third under.
5 Mimolette: A major, 4/4 at 152, two bars a line, talk-sung on three or four notes: the deadpan robot.
"""
import gb

MEL = {
    # ------------------------------------------------------------ 1 Parmigiano
    'p1.v1': ['G3:1 C4:.5 D4:.5 E4:1 D4:.5 C4:.5 D4:.5 E4:.5 C4:1',
              'D4:1 B3:.5 G3:.5 A3:.5 B3:.5 D4:1 C4:1 B3:1',
              'E4:1 E4:.5 D4:.5 C4:.5 D4:.5 E4:1 F4:1 C4:1',
              'D4:1 B3:.5 G3:.5 D4:1 C4:.5 B3:.5 D4:.5 B3:.5 C4:1'],
    'p1.ch': ['G4:1 G4:1 G4:.5 E4:.5 F4:.5 E4:.5 D4:1 C4:1',
              'D4:1 E4:.5 F4:.5 E4:1 D4:3',
              'B3:1 D4:.5 D4:.5 D4:.5 E4:.5 F4:1 E4:1 D4:1',
              'G3:1 A3:.5 B3:.5 D4:1 C4:3',
              'E4:1 G4:1 G4:1 F4:1 E4:2',
              'F4:1 E4:.5 D4:.5 C4:1 D4:1 F4:2',
              'G4:1 F4:.5 E4:.5 D4:1 D4:1 B3:2',
              'C4:1 D4:.5 E4:.5 D4:1 B3:1 C4:2'],
    'p1.v2': ['G3:1 C4:.5 D4:.5 E4:1 D4:.5 C4:.5 D4:.5 E4:.5 C4:1',
              'D4:1 B3:.5 G3:.5 A3:.5 B3:.5 D4:.5 C4:.5 B3:1 B3:1',
              'E4:.5 D4:.5 C4:1 E4:1 D4:.5 E4:.5 F4:.5 E4:.5 C4:1',
              'B3:.5 D4:.5 D4:.5 D4:.5 E4:.5 D4:.5 B3:.5 D4:1 B3:.5 C4:1',
              'G3:1 C4:.5 D4:.5 E4:1 D4:.5 C4:.5 D4:.5 E4:.5 D4:.5 C4:.5',
              'D4:.5 D4:.5 B3:.5 D4:.5 B3:.5 G3:.5 A3:.5 B3:.5 D4:.5 C4:.5 B3:1',
              'E4:.5 E4:.5 E4:.5 E4:.5 D4:.5 C4:1 E4:.5 F4:.5 E4:.5 C4:1',
              'G4:1 E4:.5 F4:.5 G4:.5 D4:.5 E4:.5 D4:.5 B3:.5 D4:.5 C4:1'],
    'p1.v3': ['G3:.5 C4:.5 D4:.5 E4:1 D4:.5 C4:.5 D4:.5 E4:.5 C4:1.5',
              'D4:1 B3:.5 G3:.5 B3:.5 A3:.5 B3:.5 D4:.5 C4:.5 B3:.5 B3:1',
              'E4:1 E4:.5 D4:.5 C4:.5 D4:.5 E4:.5 F4:.5 E4:.5 C4:1.5',
              'B3:.5 D4:.5 D4:.5 B3:.5 D4:1 C4:.5 B3:.5 D4:.5 B3:.5 C4:1',
              'G3:1 C4:.5 D4:.5 E4:.5 D4:.5 C4:.5 D4:.5 E4:.5 C4:1.5',
              'D4:1 D4:1 D4:1 B3:.5 D4:.5 C4:.5 B3:.5 B3:1',
              'E4:.5 E4:.5 F4:1 G4:1 F4:.5 E4:.5 D4:.5 E4:.5 F4:1',
              'D4:.5 D4:.5 D4:1 B3:1 G3:3'],
    # ------------------------------------------------------------ 2 Roquefort
    'r2.ch': ['F4:.75 D4:.75 E4:.5 F4:.5 E4:.5 D4:1',
              'Bb3:.5 C4:.5 D4:.75 C4:.25 Bb3:1 A3:.5 G3:.5',
              'A3:.5 C#4:.5 E4:.5 E4:.5 F4:1 E4:.5 C#4:.5',
              'D4:.5 E4:.25 F4:.75 E4:.5 D4:.5 C#4:.5 D4:1'],
    'r2.br': ['D4:.5 D4:.5 D4:.5 C4:.5 Bb3:.5 C4:.5 D4:1',
              'D4:.5 D4:.5 D4:.5 C4:.5 Bb3:.5 A3:.5 G3:1',
              'E4:.5 E4:.25 E4:.25 E4:.5 C#4:.5 E4:.5 F4:.5 E4:.5 C#4:.5',
              'A3:.25 D4:.5 D4:.25 E4:.5 F4:.5 E4:.5 D4:.25 C#4:.5 D4:.25 D4:.5'],
    # ------------------------------------------------------------ 3 Epoisses
    'e3.hook': ['E4:.75 D4:.25 E4:.75 D4:.25 B3:.5 D4:.5 B3:.25 E4:.75',
                'G4:.75 E4:.25 E4:.5 D4:.5 C#4:.5 D4:.5 E4:.25 E4:.75',
                'E4:.5 G4:.5 E4:.5 D4:.5 B3:.25 D4:.25 E4:.5 D4:.25 E4:.75',
                'E4:.25 G4:.5 E4:.25 D4:.25 E4:.75 C#4:.25 D4:.25 E4:.5 D4:.5 B3:.5'],
    # ------------------------------------------------------------ 4 Burrata
    'b4.v1': ['E4:1 D4:.5 C4:1 B3:.5 A3:1 C4:.5 A3:.5 C4:.5 D4:.5 C4:2',
              'E4:1 E4:.5 D4:1 C4:.5 E4:1 D4:.5 C4:.5 B3:.5 C4:.5 B3:2',
              'E4:1 D4:.5 C4:.5 A3:2 A3:.5 C4:1 D4:.5 C4:2',
              'C4:.5 D4:.5 E4:1 D4:.5 C4:1.5 B3:.5 C4:.5 D4:.5 B3:.5 B3:2'],
    'b4.pre': ['C4:.5 E4:.5 E4:.5 D4:.5 C4:2',
               'C4:.5 F4:1 E4:.5 C4:2',
               'C4:.5 D4:.5 E4:1 D4:2',
               'D4:.5 E4:1 D4:.5 D4:2'],
    'b4.ch': ['E4:1 C4:1 E4:1 C4:1 F4:1 E4:1 D4:1 C4:1',
              'E4:1 E4:.5 D4:.5 C4:1 C4:1 D4:1 C4:1 B3:2',
              'E4:1 C4:1 E4:2 F4:1 E4:1 C4:2',
              'E4:1 D4:1 C4:1 D4:1 E4:1 D4:1 B3:2'],
    'b4.v2': ['E4:1 E4:.5 D4:.5 C4:1 A3:1 C4:1 C4:3',
              'E4:1 D4:.5 C4:.5 E4:2 D4:1 C4:1 B3:2',
              'C4:.5 D4:.5 E4:1 C4:2 F4:1 E4:1 C4:2',
              'E4:1 D4:1 C4:2 D4:.5 C4:.5 D4:1 B3:2'],
    # ------------------------------------------------------------ 5 Mimolette
    'm5.v1': ['A3:.5 A3:.5 A3:.5 A3:.5 A3:.5 C#4:1 A3:.5 A3:.5 B3:.5 B3:.5 C#4:1.5 r:1',
              'A3:.5 A3:.5 A3:.5 A3:.5 C#4:.5 C#4:.5 r:.5 B3:.5 B3:.5 B3:.5 A3:1.5 r:1.5',
              'C#4:.5 C#4:.5 A3:1 r:.5 A3:.5 A3:.5 E4:1 C#4:1 r:2.5',
              'A3:.5 A3:.5 A3:1 A3:.5 A3:1 A3:1.5 r:3'],
    'm5.ch': ['A3:.5 A3:.5 C#4:1 A3:1 r:1',
              'E4:.5 E4:.5 C#4:.5 C#4:.5 B3:.5 B3:.5 A3:.5 A3:.5 B3:.5 C#4:.5 A3:2 r:1',
              'A3:.5 B3:.5 C#4:2 r:1',
              'C#4:.5 C#4:.5 E4:1 C#4:1 A3:.5 A3:.5 B3:.5 A3:1.5 r:2'],
    'm5.v2': ['A3:.5 A3:.5 A3:.5 C#4:1 A3:.5 A3:.5 A3:.5 B3:1.5 r:2.5',
              'A3:.5 A3:.5 A3:.5 C#4:1 A3:.5 A3:.5 A3:.5 A3:.5 A3:1.5 r:1.5',
              'A3:.5 A3:.5 A3:.5 C#4:.5 A3:.5 A3:.5 B3:.5 B3:.5 C#4:1.5 r:2.5',
              'A3:.5 C#4:.5 C#4:.5 E4:1 C#4:.5 C#4:.5 B3:.5 B3:.5 A3:2 r:1.5'],
    'm5.v3': ['A3:.5 A3:.5 C#4:1 A3:.5 A3:.5 B3:.5 B3:.5 A3:1.5 r:2.5',
              'A3:.5 A3:.5 C#4:.5 A3:.5 A3:.5 A3:.5 B3:.5 A3:1.5 r:3',
              'C#4:.5 C#4:.5 E4:1 C#4:.5 C#4:.5 B3:.5 A3:1.5 r:3',
              'C#4:.5 C#4:.5 E4:1 C#4:.5 B3:.5 B3:.5 A3:.5 B3:.5 A3:1.5 r:2'],
}

# how each sung line id is voiced: (the melody it uses, semitones, diatonic steps in (key, scale) or None)
VOICING = {
    'p1.v1': ('p1.v1', -12, None), 'p1.ch': ('p1.ch', -12, None), 'p1.chv': ('p1.ch', 0, None),
    'p1.v2': ('p1.v2', -12, None), 'p1.v3': ('p1.v3', -12, None),
    'r2.ch': ('r2.ch', 0, None), 'r2.br': ('r2.br', 0, None),
    'e3.hook': ('e3.hook', 0, None), 'e3.hookb': ('e3.hook', -12, None),
    'b4.v1': ('b4.v1', 0, None), 'b4.pre': ('b4.pre', 0, None), 'b4.ch': ('b4.ch', 0, None),
    'b4.chm': ('b4.ch', 0, (-2, 9, 'minor')), 'b4.v2': ('b4.v2', 0, None),
    'm5.v1': ('m5.v1', 0, None), 'm5.ch': ('m5.ch', 0, None), 'm5.v2': ('m5.v2', 0, None), 'm5.v3': ('m5.v3', 0, None),
}
SCALES = {'minor': [0, 2, 3, 5, 7, 8, 10], 'major': [0, 2, 4, 5, 7, 9, 11]}


def midi(p):
    return float(gb.note(p))


def diatonic(m, steps, key, scale):
    """Move a note by scale steps (-2: a third down) in the key; a note outside the scale moves with its
    nearest scale note"""
    pcs = [(key + s) % 12 for s in SCALES[scale]]
    ladder = [o * 12 + pc for o in range(0, 10) for pc in sorted(pcs)]
    ladder.sort()
    i = min(range(len(ladder)), key=lambda j: abs(ladder[j] - m))
    return ladder[i + steps] + (m - ladder[i])


def parse(line, shift=0, harm=None):
    """'G3:1 C4:.5 ...' -> one entry per syllable: (beat, beats, midi), or a tuple of them for a melisma"""
    out, beat = [], 0.0
    for tok in line.split():
        parts = tok.split('+')
        notes = []
        for p in parts:
            name, dur = p.split(':')
            dur = float(eval(dur, {}))
            if name == 'r':
                beat += dur
                continue
            m = midi(name)
            if harm:
                m = diatonic(m, *harm)
            notes.append((beat, dur, m + shift))
            beat += dur
        if notes:
            out.append(notes[0] if len(notes) == 1 else tuple(notes))
    return out, beat


def lines(id_):
    """The notes of every line of a sung line id, as this voice sings them"""
    mel, shift, harm = VOICING[id_]
    return [parse(l, shift, harm)[0] for l in MEL[mel]]


def length(id_, k):
    mel, _, _ = VOICING[id_]
    return parse(MEL[mel][k])[1]

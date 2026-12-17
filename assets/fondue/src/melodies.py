"""The sung lines' melodies, one note per syllable, written like a lead sheet.

A line is "pitch:beats" tokens, one per syllable in the order of ../vocals.json's "sing" text; "r:beats" is
a rest; "p:b+p:b" is one syllable over several notes. Every line starts on its own beat 0 and the song places
it. Pitches are written at concert pitch; VOICING says how each voice sings a line.

Life Is a Fondue: 4/4 at 98, the hook in A flat major over F minor, D flat, A flat, E flat (one chord a bar),
a line a bar. The lines that end early leave the last beat for the crowd's answer (FONDUE!, LOW!, YOU PAY!);
the others fill the bar. Her range here is A flat 3 to A flat 4, as on Cultured; the last hook goes up a tone
in the mix. The yodel flips between chest and head voice in sixths.
"""
import gb

MEL = {
    'f1.hook': ['C4:.5 C4:.5 Bb3:.5 C4:.5 F4:1',                 # Life is a fondue,          (FONDUE!)
                'Ab3:.5 Bb3:.5 C4:1 Db4:1',                       # keep the fire low,         (LOW!)
                'Eb4:.5 Eb4:.5 Eb4:.5 C4:.5 Eb4:.5 F4:.5 Eb4:.5 C4:.5',   # everybody in the same pot,
                'Bb3:.5 Bb3:.5 C4:.5 Eb4:1 Db4:.5 C4:1',          # nobody eats alone.
                'Ab3:.5 Ab3:.5 C4:.5 Bb3:.5 Ab3:1',               # drop your bread, you pay,  (YOU PAY!)
                'Eb4:.5 Eb4:.5 F4:.5 Eb4:.5 C4:.5 Eb4:.5 C4:1',   # the best part's at the bottom,
                'Bb3:1 Eb4:1 F4:1 Ab4:1'],                        # so stay, stay, stay.       (STAY!)
    'f1.yo': ['Ab3:.5 F4:.25 C4:.25 Ab4:.5 F4:1.5'],              # Yo-de-lay-hee-hoo!
}

# how each sung line id is voiced: (the melody it uses, semitones, diatonic steps in (key, scale) or None)
VOICING = {'f1.hook': ('f1.hook', 0, None), 'f1.yo': ('f1.yo', 0, None)}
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

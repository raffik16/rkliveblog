"""Print Cultured's lyric sheet from ../vocals.json, in the order the songs play it.

usage: python3 -I sheet.py > ../LYRICS.md
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, '..', 'vocals.json')))
LINES = {l['id']: l for s in D['songs'] for l in s['lines']}
GANG = D['gang'][0]['lyric']
WHO = dict(her='Her', nonno='Nonno', marco='Marco', baron='The Baron')

# (section, [line id or ('gang', k) or ('id', [line numbers])])
ORDER = {
    1: [('Intro', ['p1.intro']), ('Verse 1', ['p1.v1']), ('Chorus (Nonno and the village)', ['p1.ch']), ('Verse 2', ['p1.v2']),
        ('Chorus', [('p1.ch', [0, 1, 2, 3])]), ('Verse 3', ['p1.v3', 'p1.v3s']), ('Bridge (spoken)', ['p1.br']),
        ('Last chorus, up a whole step', ['p1.ch']), ('Outro', [('gang', 4), 'p1.out'])],
    2: [('The legend (spoken)', ['r2.legend']), ('Verse 1 (spoken in time)', ['r2.v1']), ('Chorus', ['r2.ch']),
        ('Verse 2', ['r2.v2']), ('Verse 3', ['r2.v3']), ('Chorus', ['r2.ch']), ('Bridge', ['r2.br']),
        ('History (spoken)', ['r2.hist']), ('The shepherd', ['r2.end']), ('Chorus', ['r2.ch'])],
    3: [('Intro', ['e3.intro', ('gang', 6)]), ('Verse 1', ['e3.v1']), ('Hook (her on top, the Baron an octave under)', ['e3.hook']),
        ('Verse 2', ['e3.v2']), ('Hook', ['e3.hook']), ('Verse 3', ['e3.v3', ('e3.adlib', [0])]),
        ('Breakdown (spoken)', ['e3.break', ('e3.adlib', [1])]), ('Hook x2, the crowd shouting along', ['e3.hook']),
        ('Outro', [('e3.adlib', [2])])],
    4: [('Intro', ['b4.intro', 'b4.introh', 'b4.intro2']), ('Verse 1 (Marco)', ['b4.v1', 'b4.five']), ('Pre-chorus (her)', ['b4.pre']),
        ('Chorus (both, Marco a third under)', ['b4.ch']), ('Verse 2 (her)', ['b4.v2']), ('Pre-chorus', ['b4.pre']),
        ('Chorus', ['b4.ch']),
        ('Bridge (spoken)', [('b4.brm', [0]), ('b4.brh', [0]), 'b4.rags', ('b4.brm', [1]), ('b4.brh', [1]), ('b4.brm', [2]),
                             ('b4.brh', [2, 3]), ('b4.brm', [3])]),
        ('Chorus, with the vocoder', ['b4.ch', ('b4.brh', [4])]), ('Outro', [('b4.brm', [4])])],
    5: [('Intro (deadpan)', ['m5.intro']), ('Verse 1', ['m5.v1']),
        ('Chorus', [('gang', 0), ('m5.ch', [0]), ('gang', 0), ('m5.ch', [1]), ('gang', 0), ('m5.ch', [2, 3]), ('gang', 0)]),
        ('Verse 2', ['m5.v2', 'm5.v2s']), ('Chorus', ['(as before)']),
        ('The facts', [('m5.br', [0]), ('gang', 1), ('m5.br', [1, 2]), ('gang', 2), ('m5.br', [3]), ('gang', 3), ('m5.br', [4]),
                       ('gang', 0), ('m5.br', [5])]),
        ('Verse 3', ['m5.v3']), ('Chorus', ['(as before)']), ('Outro', ['m5.out'])],
}


def lines_of(item):
    if item == '(as before)':
        return ['*(as before)*']
    if isinstance(item, tuple) and item[0] == 'gang':
        return [f'**THE GANG:** {GANG[item[1]]}']
    id_, ks = (item, None) if isinstance(item, str) else item
    l = LINES[id_]
    ly = l['lyric']
    ks = range(len(ly)) if ks is None else ks
    who = WHO[l['voice']]
    return [f'**{who}:** ' + ' '.join(ly[k] for k in ks)] if l['part'] not in ('sung', 'spoken in time', 'rapped') else \
        [f'{ly[k]}' for k in ks]


def main():
    out = [f"# {D['ep']}: lyric sheet\n", f"{D['artist']}. Five cheeses, five genres; every song walks its cheese's real "
           "process in order, in US units. Sung and rapped lines are plain; spoken lines name who says them.\n"]
    for s in D['songs']:
        out += [f"## {s['n']}. {s['title']}\n", f"*{s['cheese']}, {s['place']}. {s['style']}. {s['bpm']} BPM, {s['key']}, {s['meter']}.*\n"]
        for sec, items in ORDER[s['n']]:
            out.append(f'**[{sec}]**  ')
            for it in items:
                for line in lines_of(it):
                    out.append(line + '  ')
            out.append('')
    out.append('## Spelled for the voices\n')
    out.append('ElevenLabs reads some words better spelled the way they sound; the sheet above shows them properly:\n')
    out += [f'- {a}: *{b}*' for a, b in D['pronunciation']]
    print('\n'.join(out))


if __name__ == '__main__':
    main()

"""Print the single's lyric sheet from ../vocals.json, in the order the song plays it.

usage: python3 -I sheet.py > ../LYRICS.md
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, '..', 'vocals.json')))
LINES = {l['id']: l for s in D['songs'] for l in s['lines']}
GANG = D['gang'][0]['lyric']


def ly(id_, k=None):
    l = LINES[id_]['lyric']
    return l if k is None else [l[k]]


def hook(up=False):
    h = ly('f1.hook')
    rows = [(h[0], GANG[0]), (h[1], GANG[1]), (h[2], GANG[2]), (h[3], None),
            (h[0], GANG[0]), (h[4], GANG[3]), (h[5], None), (h[6], GANG[4])]
    out = [f'{a}' + (f' *({b})*' if b else '') for a, b in rows]
    return out + (['*(up a tone)*'] if up else [])


ORDER = [
    ('Tag', ['*(a match is struck, the burner catches, the pot starts to bubble)*', '*Queso... Shower.*']),
    ('Intro', ly('f1.in') + ['*Yo-de-lay-hee-hoo!*']),
    ('Hook', hook()),
    ('Verse', ly('f1.v1')),
    ('Build', ['*(the music stops: plop)*', f'*{GANG[5]}*'] + ly('f1.b2') + [f'*{GANG[6]}*']),
    ('Hook', hook()),
    ('Bridge', ly('f1.br', 0) + ly('f1.br', 1) + ly('f1.br', 2) + ['*(laughter)*'] + ly('f1.br', 3)
     + ['*(a fork scrapes the crust off the bottom)*'] + ly('f1.br', 4) + ly('f1.br', 5) + ['*(the match again)*']),
    ('Hook, up a tone', hook()),
    ('At the table', ['*(friends laughing, glasses clink)*'] + ly('f1.out', 0) + [f'*{GANG[7]}*'] + ly('f1.out', 1)
     + ['*Yo-de-lay-hee-hoo!* (far away)']),
]


def main():
    s = D['songs'][0]
    out = [f"# {D['single']}: lyric sheet\n",
           f"{D['artist']}. {s['style']}. {s['key'][0].upper() + s['key'][1:]}.\n",
           "Her lines are plain; the friends at the table answer in *italics*.\n"]
    for name, rows in ORDER:
        out += [f'## {name}\n', '  \n'.join(rows) + '\n']
    out += ['## Pronunciation (what the voice was sent)\n'] + [f'- {a}: *{b}*' for a, b in D['pronunciation']]
    print('\n'.join(out))


if __name__ == '__main__':
    main()

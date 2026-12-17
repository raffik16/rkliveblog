"""Red Eye, round three: Queso (the cheese song that replaces Turb), Final Approach's city roll call and the
Spanish hype. Sent once and never repeated; a file that already exists is skipped.

usage: python3 -I burn_round3.py <vocals dir> [--dry]

Reads every line marked "round": 3 in ../vocals.json and sends one request per voice and model, so the whole
round is four requests. To keep the credits down:
  - eleven_v4 only for the sung hook; eleven_v4_turbo (half the credits per character) for everything else
  - one take of each line: doubles, stacks and crowds are made from the takes, not bought
  - one delivery tag per line, since tags are billed as characters
  - the crowd's KAY-SO!, SAY CHEESE! and the sign-off come from the bank, already made
Lines marked "split" go one sentence per paragraph, so cut.py can index every shout on its own.
"""
import base64
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from burn_teasers import post  # noqa: E402

FILES = {('her', 'eleven_v4'): 'her_x11_queso', ('her', 'eleven_v4_turbo'): 'her_x12_round3',
         ('crew_a', 'eleven_v4_turbo'): 'crew_a_x3', ('captain', 'eleven_v4_turbo'): 'captain_x1'}


def paragraphs(line):
    if not line.get('split'):
        return [line['text']]
    return [p for p in re.split(r'(?<=[.!?])\s+', line['text']) if p]


def jobs(vocals, rnd=3, files=FILES):
    d = json.load(open(vocals))
    lines = [l for t in d['tracks'] for l in t['lines']] + d['bank']
    out = {}
    for l in lines:
        if l.get('round') == rnd:
            out.setdefault((l['voice'], l['model']), []).extend(paragraphs(l))
    return [(files[k], d['voices'][k[0]]['voice_id'], k[1], '\n\n'.join(v)) for k, v in out.items()]


def main(vdir, dry, rnd=3, files=FILES):
    js = jobs(os.path.join(HERE, '..', 'vocals.json'), rnd, files)
    est = sum(len(t) * (0.5 if m.endswith('turbo') else 1.0) for _, _, m, t in js)
    print(f'{len(js)} requests, {sum(len(t) for *_, t in js)} characters, about {est:.0f} credits')
    for name, _, model, text in js:
        print(f'  {name:16} {model:16} {len(text):4} characters, {text.count(chr(10) * 2) + 1} paragraphs')
    if dry:
        return
    for name, voice, model, text in js:
        path = os.path.join(vdir, name)
        if os.path.exists(path + '.mp3'):
            print(f'{name:16} already made, skipped'); continue
        code, cost = post(f'/v1/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128',
                          dict(text=text, model_id=model, voice_settings=dict(stability=0.4)), path + '.json')
        if code == '200':
            d = json.load(open(path + '.json'))
            open(path + '.mp3', 'wb').write(base64.b64decode(d.pop('audio_base64')))
            json.dump(dict(text=text, model=model, **d), open(path + '.timing.json', 'w'))
        os.remove(path + '.json')
        print(f'{name:16} HTTP {code}  cost {cost}')


if __name__ == '__main__':
    main(sys.argv[1], '--dry' in sys.argv)

"""Red Eye, round two: the shouts the renamed songs need. Sent once and never repeated.

usage: python3 -I burn_round2.py <out dir> [--dry]

"Lifted" answers "How high?" with LIFTED!, the title track gets RED EYE LIT!, and Final Approach's second build
gets BRACE FOR IMPACT!. In the saved crew voices (vocals/voices.json) and hers, several deliveries each so they stack.
"""
import base64
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from burn_teasers import HER, post  # noqa: E402

CREW = {
    'crew_a': ["Lifted!", "Red eye lit!", "Brace for impact!"],
    'crew_b': ["Lifted!", "Red eye lit!", "Brace for impact!"],
}
DELIVERIES = ('[shouting]', '[aggressive, shouting]', '[hyped, shouting]')
HER_LINES = "[shouting] Lifted!\n\n[excited] Lifted!\n\n[shouting] Red eye lit!"


def main(out, dry):
    voices = json.load(open(os.path.join(out, 'voices.json')))
    jobs = [('her_x10_round2', HER, HER_LINES)]
    jobs += [(f'{who}_x2', voices[who]['voice_id'], '\n\n'.join(f'{d} {l}' for l in lines for d in DELIVERIES))
             for who, lines in CREW.items()]
    print(f'text to send: {sum(len(t) for _, _, t in jobs)} characters in {len(jobs)} requests')
    if dry:
        return
    for name, voice, text in jobs:
        path = os.path.join(out, name)
        if os.path.exists(path + '.mp3'):
            print(f'{name:18} already made, skipped'); continue
        code, cost = post(f'/v1/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128',
                          dict(text=text, model_id='eleven_v4', voice_settings=dict(stability=0.4)), path + '.json')
        if code == '200':
            d = json.load(open(path + '.json'))
            open(path + '.mp3', 'wb').write(base64.b64decode(d.pop('audio_base64')))
            json.dump(dict(text=text, **d), open(path + '.timing.json', 'w'))
        os.remove(path + '.json')
        print(f'{name:18} HTTP {code}  cost {cost}')


if __name__ == '__main__':
    main(sys.argv[1], '--dry' in sys.argv)

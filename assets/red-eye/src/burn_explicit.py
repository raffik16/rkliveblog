"""Red Eye, explicit: the lines the teasers need that changed, sent once and never repeated.

usage: python3 -I burn_explicit.py <out dir> [--dry]

Her rewritten hook lines (eleven_v4, with timestamps), and the crew's explicit shouts in the two crew
voices saved from the designs (vocals/voices.json), each shout twice in two deliveries so they stack.
Clean versions of every line stay in ../vocals.json for radio edits.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from burn_teasers import HER, post  # noqa: E402

HER_X = {
    'her_x01_wheels_up': (
        "[smooth, confident] L.A. in the rear view, burning like a flare. Wheels up, wheels up, fuck it, catch me in the air.\n\n"
        "[sings] L.A. in the rear view, burning like a flare. Wheels up, wheels up, fuck it, catch me in the air.\n\n"
        "[laughs] Fuck it."),
    'her_x02_map_of_lights': (
        "[cool, low] From up here I see it, every damn thing I chase. Getting smaller in the dark, still lighting up the place.\n\n"
        "[cold] Look at this shit."),
    'her_x03_altitude': (
        "[commanding] Thirty thousand feet, can you feel that shit in your seat? Cloud nine was the ground floor, "
        "now we're high as fuck on the beat.\n\n"
        "[shouting] How fucking high?!\n\n"
        "[laughs] Too fucking high."),
    'her_x05_turbulence': (
        "[tense, clipped] Shake, shake, the whole damn plane rocking. Hold tight, ain't nobody stopping. Lights flicker, "
        "the masks come down. Turbulence, we don't fucking touch the ground.\n\n"
        "[whispers] Oh shit..."),
    'her_x06_closest_thing': (
        "[sings] If the night is long, then I'll fly it slow. Long distance, but you're the closest damn thing I know.\n\n"
        "[tender] If the night is long, then I'll fly it slow. Long distance, but you're the closest damn thing I know."),
    'her_x07_red_eye': (
        "[sings] Red eye, red eye, I been up all fucking night. Chasing down the sunrise, holding on tight.\n\n"
        "[soulful] We land in the morning, and the whole damn morning's mine."),
    'her_x08_final_approach': (
        "[excited] Coming in hot! Tray tables up, seatbacks up, coming in hot! Sun on the river, give it every damn "
        "thing you got. Hello, New York, motherfucker, we're coming in hot!"),
    'her_x09_wheels_down': (
        "[triumphant] Touchdown! West coast night, east coast morning. Touchdown! Never slept a fucking minute, never "
        "gave a warning. Wheels on the ground, and the sun coming through. Flew the whole damn night just to play it for you."),
}

CREW_X = {
    'crew_a': ["Say cheese, motherfuckers!", "Fuck it!", "Wheels the fuck up!", "Look at this shit!", "Hold the fuck on!",
               "Hot as fuck!", "Touchdown, motherfucker!", "Kay-so!", "Oh shit!"],
    'crew_b': ["Say cheese, motherfuckers!", "Damn!", "Too fucking high!", "Oh shit!", "Up all fucking night!",
               "Damn right!", "Kay-so!", "Hot as fuck!", "Fuck it!"],
}
DELIVERIES = ('[shouting]', '[aggressive, shouting]')


def crew_text(lines):
    return '\n\n'.join(f'{d} {l}' for l in lines for d in DELIVERIES)


def main(out, dry):
    voices = json.load(open(os.path.join(out, 'voices.json')))
    jobs = [(name, HER, text) for name, text in HER_X.items()]
    jobs += [(f'{who}_x', voices[who]['voice_id'], crew_text(lines)) for who, lines in CREW_X.items()]
    print(f'text to send: {sum(len(t) for _, _, t in jobs)} characters in {len(jobs)} requests')
    if dry:
        return
    import base64
    for name, voice, text in jobs:
        path = os.path.join(out, name)
        if os.path.exists(path + '.mp3'):
            print(f'{name:24} already made, skipped'); continue
        code, cost = post(f'/v1/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128',
                          dict(text=text, model_id='eleven_v4', voice_settings=dict(stability=0.4)), path + '.json')
        if code == '200':
            d = json.load(open(path + '.json'))
            open(path + '.mp3', 'wb').write(base64.b64decode(d.pop('audio_base64')))
            json.dump(dict(text=text, **d), open(path + '.timing.json', 'w'))
        os.remove(path + '.json')
        print(f'{name:24} HTTP {code}  cost {cost}')


if __name__ == '__main__':
    main(sys.argv[1], '--dry' in sys.argv)

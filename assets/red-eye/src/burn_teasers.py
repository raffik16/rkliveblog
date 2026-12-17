"""Red Eye: the vocals for the eight teasers. Every request is sent once and never repeated.

usage: python3 -I burn_teasers.py <out dir> [--dry]

Her lines go one request per song to text to speech (eleven_v4, with timestamps), each hook said more
than once in different deliveries so a single request still leaves a choice. The crew and the captain
are designed voices (eleven_ttv_v3): the sample text is every line they have in the teasers, so the
three previews of a design are three different women saying all of them. Two crew designs give six
voices to stack into a crowd, and no voice slot is used. Lines follow ../vocals.json.
"""
import base64
import json
import os
import subprocess
import sys

API = 'https://api.elevenlabs.io'
HER = 'P5ZLj1i7V9rAqWyeTKpj'  # "Bite Size vocal", saved in the account

TAG = "[whispers] Kay-so... Shower.\n\n[whispers] Kay-so... Shower.\n\n[softly, close] Kay-so Shower."

HER_LINES = {
    'her_01_wheels_up': (
        "[smooth, confident] Top down to the runway, palm trees waving bye. Wheels up at midnight, we're leaving "
        "on the red eye. L.A. in the rear view, burning like a flare. Wheels up, wheels up, catch me in the air.\n\n"
        "[sings] Top down to the runway, palm trees waving bye. Wheels up at midnight, we're leaving on the red eye.\n\n"
        "Wheels... up. Wheels... up. Catch me... in the air.\n\n"
        "[confident] Gate fifty-four.\n\n"
        "[whispers] Midnight..."),
    'her_02_map_of_lights': (
        "[cool, low] Window seat, the city's just a map of lights. A million little windows, every one a life. "
        "From up here I see it, everything I chase. Getting smaller in the dark, still lighting up the place.\n\n"
        "[sings] Window seat, the city's just a map of lights. A million little windows, every one a life.\n\n"
        "[cold] Look.\n\n[cold] Look.\n\n[cold] Look down.\n\n"
        "[whispers] Every one a life..."),
    'her_03_altitude': (
        "[commanding] How high?\n\nHow loud?\n\n"
        "[commanding] Thirty thousand feet, can you feel it in your seat? Cloud nine was the ground floor, "
        "now we're living on the beat.\n\n"
        "[shouting] How high?!\n\n[shouting] How loud?!\n\n"
        "[laughs] Clouds!"),
    'her_05_turbulence': (
        "[tense, clipped] Shake, shake, the whole plane rocking. Hold tight, ain't nobody stopping. Lights flicker, "
        "the masks come down. Turbulence, we don't touch the ground.\n\n"
        "[tense] Brace.\n\n[tense] Brace.\n\n[tense] Brace.\n\n"
        "[whispers] Breathe..."),
    'her_06_closest_thing': (
        "[tender] Long distance, but you're the closest thing I know. Two time zones, and I'm still not letting go. "
        "If the night is long, then I'll fly it slow. Long distance, but you're the closest thing I know.\n\n"
        "[sings] Long distance, but you're the closest thing I know. Two time zones, and I'm still not letting go.\n\n"
        "[softly] Still here...\n\n"
        "[whispers] Call me."),
    'her_07_red_eye': (
        "[soulful] Red eye, red eye, I been up all night. Chasing down the sunrise, holding on tight. Red eye, "
        "red eye, don't you close your eyes. We land in the morning, and the morning's mine.\n\n"
        "[sings] Red eye, red eye, I been up all night. Chasing down the sunrise, holding on tight.\n\n"
        "[confident] Still up.\n\n"
        "[laughs] Ha!"),
    'her_08_final_approach': (
        "[excited] Coming in hot! Tray tables up, seatbacks up, coming in hot! Sun on the river, give it everything "
        "you got. Hello, New York, we're coming in hot!\n\n"
        "[shouting] Coming in...!"),
    'her_09_wheels_down': (
        "[triumphant] Touchdown! West coast night, east coast morning. Touchdown! Never slept a minute, never gave "
        "a warning. Wheels on the ground, and the sun coming through. Flew the whole night just to play it for you.\n\n"
        "[excited] Good morning!"),
}

# Shouts, one per line, so each preview can be cut at its pauses. Order matters: cut.py names them by it.
CREW_A = ["WHEELS UP!", "THREE!", "TWO!", "ONE!", "LIFT OFF!", "LOOK!", "HIGHER!", "ALTITUDE!", "UP! UP! UP!",
          "LOUDER!", "HOLD ON!", "SHAKE!", "STILL UP!", "MORNING!", "HOT!", "FINAL APPROACH!", "TOUCHDOWN!",
          "WHEELS DOWN!", "EAST!", "SAY CHEESE!", "KAY-SO!", "MELT IT!", "UH!"]
CREW_B = ["TOP DOWN!", "RED EYE!", "LIGHTS!", "ALTITUDE!", "THIRTY THOUSAND!", "MASKS DOWN!", "WHOA!",
          "UP ALL NIGHT!", "HOT!", "MELT IT!", "TOUCHDOWN!", "WEST!", "EXTRA CHEESE!", "KAY-SO!", "DRIP!",
          "COME ON!", "HA!"]
CAPTAIN = ["Flight attendants, prepare for takeoff.", "We've begun our final approach.",
           "Seatbelts on, everyone. It's going to be a good night."]

DESIGNS = {
    'crew_a': dict(
        voice_description=(
            "Perfect audio quality. A young woman from Los Angeles in her twenties, a hype woman at a hip-hop show. "
            "Raspy, gritty, powerful voice, shouting every word at full energy into the microphone, confident and "
            "loud, with a little rasp on the edges. Short, punchy shouts with a beat of silence between them."),
        text='\n\n'.join(CREW_A)),
    'crew_b': dict(
        voice_description=(
            "Perfect audio quality. A young woman from New York in her twenties hyping up a crowd at a hip-hop show. "
            "Bright, sharp, cutting voice with a New York accent, shouting short words with huge energy and attitude, "
            "fast and punchy. A beat of silence between every shout."),
        text='\n\n'.join(CREW_B)),
    'captain': dict(
        voice_description=(
            "Perfect audio quality. An American woman in her forties, an airline captain speaking over the cabin "
            "intercom. Calm, dry, warm, unhurried and quietly funny; a low, steady, reassuring voice with clear "
            "diction and natural pauses."),
        text='\n\n'.join(CAPTAIN)),
}


def post(path, body, out):
    cmd = ['curl', '-s', '-D', out + '.headers', '-o', out, '-w', '%{http_code}', API + path,
           '-H', 'xi-api-key: proxy-injected', '-H', 'Content-Type: application/json',
           '--data-binary', json.dumps(body)]
    code = subprocess.run(cmd, capture_output=True, text=True).stdout
    hdr = {l.split(':', 1)[0].lower(): l.split(':', 1)[1].strip()
           for l in open(out + '.headers', errors='replace') if ':' in l}
    os.remove(out + '.headers')
    if code != '200':
        print(f'  FAILED {code}: {open(out, errors="replace").read()[:300]}')
    return code, hdr.get('character-cost') or hdr.get('x-character-count') or '?'


def main(out, dry):
    os.makedirs(out, exist_ok=True)
    her = {'her_00_tag': TAG, **HER_LINES}
    total = sum(map(len, her.values())) + sum(len(d['text']) for d in DESIGNS.values())
    print(f'text to send: {total} characters, tags included ({len(her)} speech requests, {len(DESIGNS)} designs)')
    if dry:
        return
    for name, text in her.items():
        path = os.path.join(out, name)
        if os.path.exists(path + '.mp3'):
            print(f'{name:24} already made, skipped'); continue
        code, cost = post(f'/v1/text-to-speech/{HER}/with-timestamps?output_format=mp3_44100_128',
                          dict(text=text, model_id='eleven_v4', voice_settings=dict(stability=0.5)), path + '.json')
        if code == '200':
            d = json.load(open(path + '.json'))
            open(path + '.mp3', 'wb').write(base64.b64decode(d.pop('audio_base64')))
            json.dump(dict(text=text, **d), open(path + '.timing.json', 'w'))
        os.remove(path + '.json')
        print(f'{name:24} HTTP {code}  cost {cost}')
    for name, spec in DESIGNS.items():
        path = os.path.join(out, 'design_' + name)
        if os.path.exists(path + '_0.mp3'):
            print(f'design {name:17} already made, skipped'); continue
        code, cost = post('/v1/text-to-voice/design', dict(spec, model_id='eleven_ttv_v3', auto_generate_text=False),
                          path + '.json')
        if code == '200':
            d = json.load(open(path + '.json'))
            meta = []
            for k, p in enumerate(d.get('previews', [])):
                open(f'{path}_{k}.mp3', 'wb').write(base64.b64decode(p['audio_base_64']))
                meta.append(dict(preview=k, generated_voice_id=p.get('generated_voice_id'), seconds=p.get('duration_secs')))
            json.dump(dict(spec, previews=meta), open(path + '.json', 'w'), indent=1)
        print(f'design {name:17} HTTP {code}  cost {cost}')


if __name__ == '__main__':
    main(sys.argv[1], '--dry' in sys.argv)

"""The ElevenLabs calls this single makes: text to speech with timestamps, sound effects, Voice Changer v2 and
forced alignment (voice design and saving a voice are here too). The key never appears here: the network proxy
adds it to every request."""
import base64
import json
import os
import subprocess

API = 'https://api.elevenlabs.io'
KEY = ['-H', 'xi-api-key: proxy-injected']


def _headers(path):
    hdr = {}
    for line in open(path, errors='replace'):
        if ':' in line:
            k, v = line.split(':', 1)
            hdr[k.strip().lower()] = v.strip()
    os.remove(path)
    return hdr


def post_json(path, body, out):
    """POST JSON, save the response to out. Returns (HTTP code, credits charged or '?')"""
    cmd = ['curl', '-s', '-D', out + '.headers', '-o', out, '-w', '%{http_code}', API + path, *KEY,
           '-H', 'Content-Type: application/json', '--data-binary', json.dumps(body)]
    code = subprocess.run(cmd, capture_output=True, text=True).stdout
    hdr = _headers(out + '.headers')
    if code != '200':
        print(f'  FAILED {code}: {open(out, errors="replace").read()[:400]}')
    return code, hdr.get('character-cost') or hdr.get('x-character-count') or '?'


def tts(voice_id, text, model, out_base, stability=0.45, speed=None):
    """Text to speech with character timestamps: writes out_base.mp3 and out_base.timing.json"""
    vs = dict(stability=stability)
    if speed:
        vs['speed'] = speed
    tmp = out_base + '.json'
    code, cost = post_json(f'/v1/text-to-speech/{voice_id}/with-timestamps?output_format=mp3_44100_128',
                           dict(text=text, model_id=model, voice_settings=vs), tmp)
    if code == '200':
        d = json.load(open(tmp))
        open(out_base + '.mp3', 'wb').write(base64.b64decode(d.pop('audio_base64')))
        json.dump(dict(text=text, model=model, **d), open(out_base + '.timing.json', 'w'))
    os.remove(tmp)
    return code, cost


def sfx(text, out_mp3, seconds, loop=False, influence=0.6, model='eleven_text_to_sound_v3'):
    """A sound effect from a description: writes out_mp3. With a set duration it costs about 40 credits a second."""
    hdr = out_mp3 + '.headers'
    body = dict(text=text, model_id=model, duration_seconds=seconds, prompt_influence=influence, loop=loop)
    cmd = ['curl', '-s', '-D', hdr, '-o', out_mp3, '-w', '%{http_code}', API + '/v1/sound-generation?output_format=mp3_44100_128',
           *KEY, '-H', 'Content-Type: application/json', '--data-binary', json.dumps(body)]
    code = subprocess.run(cmd, capture_output=True, text=True).stdout
    h = _headers(hdr)
    if code != '200':
        print(f'  FAILED {code}: {open(out_mp3, errors="replace").read()[:400]}')
        os.remove(out_mp3)
    return code, h.get('character-cost') or h.get('x-character-count') or '?'


def design(description, text, out_base, model='eleven_ttv_v3'):
    """Voice design: three previews of three new voices saying text. Writes out_base_0.mp3 .. _2.mp3 and
    out_base.json (the generated voice ids, to save one later)"""
    tmp = out_base + '.resp'
    code, cost = post_json('/v1/text-to-voice/design', dict(voice_description=description, text=text,
                                                             model_id=model, auto_generate_text=False), tmp)
    if code == '200':
        d = json.load(open(tmp))
        meta = []
        for k, p in enumerate(d.get('previews', [])):
            open(f'{out_base}_{k}.mp3', 'wb').write(base64.b64decode(p['audio_base_64']))
            meta.append(dict(preview=k, generated_voice_id=p.get('generated_voice_id'), seconds=p.get('duration_secs')))
        json.dump(dict(voice_description=description, text=text, previews=meta), open(out_base + '.json', 'w'), indent=1)
    os.remove(tmp)
    return code, cost


def save_voice(name, description, generated_voice_id, out):
    """Keep a designed voice in the account; returns its voice_id"""
    code, _ = post_json('/v1/text-to-voice', dict(voice_name=name, voice_description=description,
                                                   generated_voice_id=generated_voice_id), out)
    d = json.load(open(out)) if code == '200' else {}
    os.remove(out)
    return d.get('voice_id')


def change(voice_id, wav, out_mp3, mode='singing', seed=7, shift=0.0):
    """Voice Changer v2: the performance in wav (clean, dry, mono), re-sung or re-said in voice_id"""
    hdr = out_mp3 + '.headers'
    cmd = ['curl', '-s', '-D', hdr, '-o', out_mp3, '-w', '%{http_code}',
           f'{API}/v1/voice-changer/{voice_id}?output_format=mp3_44100_128', *KEY,
           '-F', f'audio=@{wav};type=audio/wav', '--form-string', 'model_id=eleven_voice_changer_v2',
           '--form-string', f'voice_changer_mode={mode}', '--form-string', f'seed={seed}']
    if shift and mode == 'singing':
        cmd += ['--form-string', f'pitch_shift_semitones={shift}']
    code = subprocess.run(cmd, capture_output=True, text=True).stdout
    h = _headers(hdr)
    if code != '200':
        print(f'  FAILED {code}: {open(out_mp3, errors="replace").read()[:400]}')
        os.remove(out_mp3)
    return code, h.get('character-cost') or h.get('x-character-count') or '?'


def align(audio, text, out_json):
    """Forced alignment: where every character and word of text is in the audio (billed like speech to text)"""
    hdr = out_json + '.headers'
    cmd = ['curl', '-s', '-D', hdr, '-o', out_json, '-w', '%{http_code}', f'{API}/v1/forced-alignment', *KEY,
           '-F', f'file=@{audio};type=audio/mpeg', '--form-string', f'text={text}']
    code = subprocess.run(cmd, capture_output=True, text=True).stdout
    h = _headers(hdr)
    if code != '200':
        print(f'  FAILED {code}: {open(out_json, errors="replace").read()[:400]}')
        os.remove(out_json)
    return code, h.get('character-cost') or h.get('x-character-count') or '?'

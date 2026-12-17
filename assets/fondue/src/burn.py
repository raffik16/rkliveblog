"""Life Is a Fondue: every ElevenLabs request, each sent once and never repeated (a file that exists is skipped).

usage: python3 -I burn.py <vocals dir> sfx [--dry]     the fondue sounds (vocals.json "sfx"), set durations
       python3 -I burn.py <vocals dir> takes [--dry]   every line of ../vocals.json, one request per voice
       python3 -I burn.py <vocals dir> align           forced alignment of every take (word and letter times)
       python3 -I burn.py <vocals dir> sing [--dry]    the sung guides (guides/*.wav) through Voice Changer v2
       python3 -I burn.py <vocals dir> design / save NAME K   new voices (none needed for this single)

Credits are kept down the way Cultured did it: eleven_v4_turbo for every line, one take of each, one delivery
tag per line, one request per voice with every line its own paragraph (the timestamps cut them apart). Sung
lines are voiced plainly; singer.py moves them onto their melodies and Voice Changer v2 re-sings them once.
Sound effects get a set duration, which bills by the second (about 40 credits a second) instead of 200 a sound.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import api  # noqa: E402

VOCALS = os.path.join(HERE, '..', 'vocals.json')


def load():
    return json.load(open(VOCALS))


def voice_id(d, who):
    vid = d['voices'][who]['voice_id']
    if not vid:
        raise SystemExit(f'{who} has no voice yet: design it and save a preview first')
    return vid


def paragraphs(line):
    """The paragraphs a line is sent as: a sung line's syllable marks taken out"""
    if line.get('sing'):
        return [s.replace('/', '') for s in line['sing']]
    return line['lines']


def requests(d):
    """One request per (voice, song): the file name, the voice, and the text (one line per paragraph)"""
    out = {}
    for s in d['songs']:
        for l in s['lines']:
            out.setdefault((l['voice'], s['n']), []).extend(paragraphs(l))
    for g in d['gang']:
        out.setdefault((g['voice'], 'gang'), []).extend(g['lines'])
    return [(f'{v}_{n if n == "gang" else "s%d" % n}', v, '\n\n'.join(p)) for (v, n), p in out.items()]


def design(vdir):
    d = load()
    for name, spec in d['designs'].items():
        base = os.path.join(vdir, 'design_' + name)
        if os.path.exists(base + '_0.mp3'):
            print(f'design {name:6} already made, skipped')
            continue
        code, cost = api.design(spec['description'], spec['text'], base)
        print(f'design {name:6} HTTP {code}  cost {cost}  ({len(spec["text"])} characters)')


def save(vdir, name, k):
    d = load()
    meta = json.load(open(os.path.join(vdir, f'design_{name}.json')))
    gid = meta['previews'][int(k)]['generated_voice_id']
    title = f"Fondue - {name.title()}"
    vid = api.save_voice(title, d['designs'][name]['description'][:500], gid, os.path.join(vdir, f'save_{name}.json'))
    if not vid:
        raise SystemExit('saving failed')
    d['voices'][name]['voice_id'] = vid
    d['voices'][name]['preview'] = int(k)
    json.dump(d, open(VOCALS, 'w'), indent=2, ensure_ascii=False)
    print(f'{name}: preview {k} saved as {vid}')


def takes(vdir, dry):
    d = load()
    js = requests(d)
    print(f'{len(js)} requests, {sum(len(t) for *_, t in js)} characters (eleven_v4_turbo)')
    for name, who, text in js:
        print(f'  {name:14} {len(text):5} characters, {text.count(chr(10) * 2) + 1} paragraphs')
    if dry:
        return
    for name, who, text in js:
        base = os.path.join(vdir, name)
        if os.path.exists(base + '.mp3'):
            print(f'{name:14} already made, skipped')
            continue
        code, cost = api.tts(voice_id(d, who), text, 'eleven_v4_turbo', base, stability=0.45)
        print(f'{name:14} HTTP {code}  cost {cost}', flush=True)


def sfx(vdir, dry):
    """Every sound effect in vocals.json, with its set duration"""
    d = load()
    total = sum(x['seconds'] for x in d['sfx'])
    print(f"{len(d['sfx'])} sound effects, {total:.1f} seconds: about {40 * total:.0f} credits at 40 a second")
    if dry:
        return
    for x in d['sfx']:
        out = os.path.join(vdir, f"sfx_{x['name']}.mp3")
        if os.path.exists(out):
            print(f"sfx {x['name']:8} already made, skipped")
            continue
        code, cost = api.sfx(x['text'], out, x['seconds'], loop=x.get('loop', False))
        print(f"sfx {x['name']:8} HTTP {code}  cost {cost}  ({x['seconds']} s)", flush=True)


def align(vdir):
    """Forced alignment of every take that has none yet: where each word really is (ElevenLabs' own character
    times can be a quarter of a second off). Billed like speech to text, about 0.3 credits a second."""
    import re
    for f in sorted(os.listdir(vdir)):
        if not f.endswith('.timing.json'):
            continue
        base = os.path.join(vdir, f[:-len('.timing.json')])
        if os.path.exists(base + '.align.json'):
            continue
        text = re.sub(r'\[[^\]]*\]\s*', '', json.load(open(base + '.timing.json'))['text'])
        code, cost = api.align(base + '.mp3', text, base + '.align.json')
        print(f'{os.path.basename(base):14} HTTP {code}  cost {cost}', flush=True)


def sing(vdir, dry):
    """Every guide in <vdir>/guides (made by guides.py) re-sung in its own voice"""
    d = load()
    gdir = os.path.join(vdir, 'guides')
    todo = sorted(f for f in os.listdir(gdir) if f.endswith('.wav'))
    secs = 0.0
    for f in todo:
        meta = json.load(open(os.path.join(gdir, f[:-4] + '.json')))
        secs += meta['seconds']
    print(f'{len(todo)} guides, {secs:.1f} seconds to re-sing')
    if dry:
        return
    for f in todo:
        meta = json.load(open(os.path.join(gdir, f[:-4] + '.json')))
        out = os.path.join(vdir, 'sung_' + f[:-4] + '.mp3')
        if os.path.exists(out):
            print(f'{f:24} already sung, skipped')
            continue
        code, cost = api.change(voice_id(d, meta['voice']), os.path.join(gdir, f), out, 'singing', seed=meta.get('seed', 7))
        print(f'{f:24} HTTP {code}  cost {cost}  ({meta["seconds"]:.1f} s)', flush=True)


if __name__ == '__main__':
    vdir, cmd = sys.argv[1], sys.argv[2]
    os.makedirs(vdir, exist_ok=True)
    if cmd == 'design':
        design(vdir)
    elif cmd == 'save':
        save(vdir, sys.argv[3], sys.argv[4])
    elif cmd == 'sfx':
        sfx(vdir, '--dry' in sys.argv)
    elif cmd == 'takes':
        takes(vdir, '--dry' in sys.argv)
    elif cmd == 'align':
        align(vdir)
    elif cmd == 'sing':
        sing(vdir, '--dry' in sys.argv)

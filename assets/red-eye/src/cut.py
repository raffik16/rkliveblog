"""Index every take: where each line starts and ends in its file, and where each word falls.

usage: python3 cut.py <vocals dir>      writes <vocals dir>/index.json

Her files are cut by their character timestamps: one entry per paragraph, its words timed. Designed
voices have no timestamps, so each preview is cut at its pauses: the lines were sent one per paragraph,
so the N-1 longest gaps are the N-1 boundaries. Entries are named by the line they hold.
"""
import json
import os
import re
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from burn_teasers import CAPTAIN, CREW_A, CREW_B  # noqa: E402

SR = 44100


def read(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def slug(text):
    return re.sub(r'[^a-z0-9]+', '_', re.sub(r'\[[^\]]*\]', '', text).lower()).strip('_')[:40]


def her(path, name, voice='her', named=False):
    """Cut a text-to-speech file at its blank lines. named: id each paragraph by its words (crew files say
    every shout twice, so a repeat gets .1)"""
    d = json.load(open(path))
    a = d['alignment']
    chars, t0s, t1s = a['characters'], a['character_start_times_seconds'], a['character_end_times_seconds']
    text = ''.join(chars)
    out, start = [], 0
    for k, para in enumerate(text.split('\n\n')):
        lo, hi = start, start + len(para)
        start = hi + 2
        idx = [i for i in range(lo, hi) if chars[i].strip()]
        tagless = [i for i in idx if not in_tag(text, i)]
        if not tagless:
            continue
        words, cur = [], []
        for i in [i for i in range(lo, hi) if not in_tag(text, i)] + [None]:
            if i is not None and (chars[i].isalnum() or chars[i] in "'-"):     # accented letters too: Époisses, país
                cur.append(i)
            elif cur:
                words.append(dict(w=''.join(chars[j] for j in cur), t0=round(t0s[cur[0]], 3), t1=round(t1s[cur[-1]], 3)))
                cur = []
        pid = f'{name}.{k}'
        if named:
            base = f'{name}.{slug(para)}'
            seen = sum(1 for o in out if o['id'].rsplit('.', 1)[0] == base)
            pid = f'{base}.{seen}'
        out.append(dict(id=pid, voice=voice, file=name + '.mp3', text=re.sub(r'\[[^\]]*\]\s*', '', para).strip(),
                        delivery=' '.join(re.findall(r'\[([^\]]*)\]', para)), t0=round(t0s[tagless[0]], 3),
                        t1=round(t1s[tagless[-1]], 3), words=words))
    return out


def in_tag(text, i):
    return text.rfind('[', 0, i + 1) > text.rfind(']', 0, i)


def segments(x, floor_db=-40.0, hop=0.01, min_gap=0.12):
    h = int(hop * SR)
    n = len(x) // h
    e = 20 * np.log10(np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)) + 1e-9)
    on = e > e.max() + floor_db
    segs, i = [], 0
    while i < n:
        if on[i]:
            j = i
            while j < n and on[j]:
                j += 1
            segs.append([i * hop, j * hop])
            i = j
        else:
            i += 1
    merged = []
    for s in segs:                       # close tiny gaps inside a word
        if merged and s[0] - merged[-1][1] < min_gap:
            merged[-1][1] = s[1]
        else:
            merged.append(s)
    return merged


def design(path, name, lines):
    segs = segments(read(path))
    if len(segs) < len(lines):
        return None, f'{len(segs)} sounds for {len(lines)} lines'
    gaps = sorted(range(len(segs) - 1), key=lambda i: segs[i + 1][0] - segs[i][1], reverse=True)[:len(lines) - 1]
    cuts = sorted(gaps)
    groups, a = [], 0
    for c in cuts + [len(segs) - 1]:
        groups.append((segs[a][0], segs[c][1]))
        a = c + 1
    return [dict(id=f'{name}.{slug(t)}', voice=name.rsplit('_', 1)[0], file=name + '.mp3', text=t,
                 t0=round(g0, 3), t1=round(g1, 3)) for t, (g0, g1) in zip(lines, groups)], None


def main(vdir):
    index, problems = [], []
    for f in sorted(os.listdir(vdir)):
        if f.endswith('.timing.json'):
            name = f[:-len('.timing.json')]
            if name.startswith('her_'):
                index += her(os.path.join(vdir, f), name)
            else:                                       # a saved crew voice: crew_a_x -> crew_a
                index += her(os.path.join(vdir, f), name, name.rsplit('_x', 1)[0], named=True)
    for who, lines in (('crew_a', CREW_A), ('crew_b', CREW_B), ('captain', CAPTAIN)):
        for k in range(3):
            name = f'design_{who}_{k}'
            got, err = design(os.path.join(vdir, name + '.mp3'), name, lines)
            for g in got or []:
                g.update(voice=who, preview=k)
            if err:
                problems.append(f'{name}: {err}')
            else:
                index += got
    json.dump(index, open(os.path.join(vdir, 'index.json'), 'w'), indent=1)
    print(f'{len(index)} lines indexed')
    for p in problems:
        print('PROBLEM', p)


if __name__ == '__main__':
    main(sys.argv[1])

"""Index every take: where each line starts and ends in its file, and where each word starts.

usage: python3 -I cut.py <vocals dir>      writes <vocals dir>/index.json

Every request was one voice and one song with every line its own paragraph, in the order of ../vocals.json,
so paragraph k of a file is the k-th paragraph burn.py sent. Entries are named <line id>.<k>, k counting
the paragraphs of that line (a sung line's k is its line of lyrics).
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from burn import load, paragraphs, requests  # noqa: E402


def in_tag(text, i):
    return text.rfind('[', 0, i + 1) > text.rfind(']', 0, i)


def index_file(path, ids):
    """Cut one text-to-speech file at its blank lines; ids: the entry id of each paragraph, in order"""
    d = json.load(open(path))
    a = d['alignment']
    chars, t0s, t1s = a['characters'], a['character_start_times_seconds'], a['character_end_times_seconds']
    text = ''.join(chars)
    paras = text.split('\n\n')
    if len(paras) != len(ids):
        raise SystemExit(f'{path}: {len(paras)} paragraphs for {len(ids)} lines')
    out, start = [], 0
    for para, (id_, voice, para_k) in zip(paras, ids):
        lo, hi = start, start + len(para)
        start = hi + 2
        keep = [i for i in range(lo, hi) if not in_tag(text, i)]
        words, cur = [], []
        for i in keep + [None]:
            if i is not None and (chars[i].isalnum() or chars[i] in "'-"):
                cur.append(i)
            elif cur:
                words.append(dict(w=''.join(chars[j] for j in cur), t0=round(t0s[cur[0]], 3), t1=round(t1s[cur[-1]], 3)))
                cur = []
        tl = [i for i in keep if chars[i].strip()]
        out.append(dict(id=id_, voice=voice, file=os.path.basename(path).replace('.timing.json', '.mp3'),
                        para=para_k, text=re.sub(r'\[[^\]]*\]\s*', '', para).strip(),
                        delivery=' '.join(re.findall(r'\[([^\]]*)\]', para)),
                        t0=round(t0s[tl[0]], 3), t1=round(t1s[tl[-1]], 3), words=words))
    return out


def main(vdir):
    d = load()
    ids = {}
    for s in d['songs']:
        for l in s['lines']:
            key = f"{l['voice']}_s{s['n']}"
            ids.setdefault(key, []).extend((f"{l['id']}.{k}", l['voice'], None) for k in range(len(paragraphs(l))))
    for g in d['gang']:
        ids[f"{g['voice']}_gang"] = [(f"gang.{g['voice']}.{k}", g['voice'], None) for k in range(len(g['lines']))]
    index = []
    for name, _, _ in requests(d):
        got = index_file(os.path.join(vdir, name + '.timing.json'), ids[name])
        for k, e in enumerate(got):
            e['para'] = k
        index += got
    json.dump(index, open(os.path.join(vdir, 'index.json'), 'w'), indent=1, ensure_ascii=False)
    print(f'{len(index)} lines indexed')


if __name__ == '__main__':
    main(sys.argv[1])

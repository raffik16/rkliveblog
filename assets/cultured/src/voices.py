"""The takes, the guides and the sung lines.

Takes: every line in ../vocals (index.json, made by cut.py), cut from its file on demand.
Guides: a sung line id (one entry of vocals.json, e.g. 'p1.ch') becomes one WAV of guide vocals, its lines one
after another with a short gap, and a JSON saying where each line starts and how far before its first beat.
burn.py sing sends that WAV to Voice Changer v2 once; sung() cuts the answer back into lines.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'never-looked-better', 'src', 'lib'))
import numpy as np  # noqa: E402
import gb  # noqa: E402
import vox  # noqa: E402
import vt  # noqa: E402
import melodies  # noqa: E402
import singer  # noqa: E402

SR = gb.SR
VOCALS = os.path.join(HERE, '..', 'vocals')
GAP = 0.15


class Takes:
    def __init__(self, vdir=VOCALS):
        self.dir = vdir
        self.ix = {e['id']: e for e in json.load(open(os.path.join(vdir, 'index.json')))}
        self.audio = {}
        self.d = json.load(open(os.path.join(HERE, '..', 'vocals.json')))
        self.lines = {l['id']: l for s in self.d['songs'] for l in s['lines']}

    def wav(self, f):
        if f not in self.audio:
            self.audio[f] = vt.read(os.path.join(self.dir, f))
        return self.audio[f]

    def clip(self, id_, pre=0.03, post=0.15):
        """A spoken line, as it was said"""
        e = self.ix[id_]
        return vox.cut(self.wav(e['file']), max(0, e['t0'] - pre), e['t1'] + post, 0.004, 0.03)

    def words(self, id_, pre=0.03):
        """The line's words with their start times relative to clip(id_, pre)"""
        e = self.ix[id_]
        base = max(0, e['t0'] - pre)
        return [dict(w=w['w'], t=w['t0'] - base) for w in e['words']]

    def aligned_words(self, id_):
        """The line's words as forced alignment found them in its take: [(word, t0, t1)] in take seconds"""
        e = self.ix[id_]
        chars = singer.aligned_chars(os.path.join(self.dir, e['file'].replace('.mp3', '.align.json')), e['para'])
        out, cur = [], []
        for c, a, b in chars + [(' ', 0, 0)]:
            if c.isspace():
                if cur:
                    out.append((''.join(x[0] for x in cur), cur[0][1], cur[-1][2]))
                cur = []
            else:
                cur.append((c, a, b))
        return out

    def shouts(self, k, who=('crew_a', 'crew_b', 'nonno', 'marco', 'baron')):
        """Every voice's take of gang shout k"""
        return [self.clip(f'gang.{w}.{k}', 0.02, 0.1) for w in who]

    # -------------------------------------------------------------- guides
    def guide_line(self, id_, k, beat_s, **kw):
        """Line k of sung id_: (audio, lead) on its melody"""
        e = self.ix[f'{id_}.{k}']
        x = self.wav(e['file'])
        chars = singer.aligned_chars(os.path.join(self.dir, e['file'].replace('.mp3', '.align.json')), e['para'])
        text = self.lines[id_]['sing'][k]
        syls = singer.syllable_times(x, chars, text)
        notes = melodies.lines(id_)[k]
        y, lead, pl = singer.guide(x, syls, notes, beat_s, **kw)
        return y, lead, pl

    def make_guides(self, id_, beat_s, out_dir, **kw):
        """Write <out_dir>/<id_>.wav (16-bit mono) and .json for Voice Changer v2"""
        os.makedirs(out_dir, exist_ok=True)
        parts, meta, t = [], [], 0.0
        for k in range(len(self.lines[id_]['sing'])):
            y, lead, pl = self.guide_line(id_, k, beat_s, **kw)
            err = singer.pitch_error(y, pl, lead)
            meta.append(dict(k=k, start=round(t, 4), lead=round(lead, 4), seconds=round(len(y) / SR, 4),
                             cents=round(err[0], 1), cents90=round(err[1], 1)))
            parts += [y, np.zeros(int(GAP * SR))]
            t += len(y) / SR + GAP
        z = np.concatenate(parts)
        z = z / (np.abs(z).max() + 1e-9) * 0.7
        path = os.path.join(out_dir, id_ + '.wav')
        gb.write(path + '.f32.wav', np.stack([z, z]))
        os.system(f'ffmpeg -v error -y -i "{path}.f32.wav" -ac 1 -c:a pcm_s16le "{path}" && rm "{path}.f32.wav"')
        voice = self.lines[id_]['voice']
        json.dump(dict(id=id_, voice=voice, seconds=round(len(z) / SR, 3), lines=meta), open(os.path.join(out_dir, id_ + '.json'), 'w'), indent=1)
        return meta

    def sung(self, id_, k, use_guide=False):
        """Line k of sung id_, re-sung by Voice Changer v2: (audio, lead). Falls back to the guide."""
        gdir = os.path.join(self.dir, 'guides')
        meta = json.load(open(os.path.join(gdir, id_ + '.json')))
        m = meta['lines'][k]
        path = os.path.join(self.dir, f'sung_{id_}.mp3')
        src = os.path.join(gdir, id_ + '.wav')
        if use_guide or not os.path.exists(path):        # the guide itself (make it with guides.py)
            z = self.wav(os.path.relpath(src, self.dir))
            off = 0
        elif os.path.exists(src):                        # re-sung: line it up with its guide
            z = self.wav(f'sung_{id_}.mp3')
            off = self.offset(id_, self.wav(os.path.relpath(src, self.dir)), z)
        else:                                            # re-sung, guide not kept: the offset measured when it was
            z = self.wav(f'sung_{id_}.mp3')
            off = meta.get('offset', 0)
        a = int(m['start'] * SR) + off
        b = a + int(m['seconds'] * SR)
        y = z[max(0, a):b].copy()
        if a < 0:
            y = np.concatenate([np.zeros(-a), y])
        r = int(0.02 * SR)
        y[:r] *= np.linspace(0, 1, r)
        y[-r * 3:] *= np.linspace(1, 0, r * 3)
        return y, m['lead']

    def offset(self, id_, guide, z):
        """Where the re-sung file lines up with its guide (samples), from their loudness envelopes"""
        key = ('off', id_)
        if key not in self.audio:
            h = 441
            eg = np.sqrt(np.convolve(guide ** 2, np.ones(h) / h, 'same')[::h])
            ez = np.sqrt(np.convolve(z ** 2, np.ones(h) / h, 'same')[::h])
            L = min(len(eg), len(ez))
            best, bk = -1, 0
            for k in range(-30, 31):
                a = eg[max(0, -k):L - max(0, k)]
                b = ez[max(0, k):L - max(0, -k)]
                n = min(len(a), len(b))
                c = np.corrcoef(a[:n], b[:n])[0, 1]
                if c > best:
                    best, bk = c, k
            self.audio[key] = bk * h
        return self.audio[key]

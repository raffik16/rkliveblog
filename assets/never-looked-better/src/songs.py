"""Full songs for Never Looked Better, built from the saved one-take vocals.

python3 -I songs.py [track numbers...]   (1 2 3 4 6 7)
Writes WAVs to $NLB_SONGS (default: a temp folder). Uses the same groovebox and vocal chain as demos.py.
"""
import json
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'lib'))
import numpy as np  # noqa: E402
import gb  # noqa: E402
import vox  # noqa: E402
import vt  # noqa: E402
import demos  # noqa: E402
from demos import Her, Words, onset, mixdown  # noqa: E402

SR, N, V = gb.SR, gb.note, demos.V
OUT = os.environ.get('NLB_SONGS', os.path.join(tempfile.gettempdir(), 'never-looked-better-songs')) + os.sep


def _active_db(x, floor=-45):
    """demos.active_db with a running sum in place of a long convolution (same numbers, much faster)"""
    m = np.abs(x).max(0) if np.ndim(x) == 2 else np.abs(x)
    h = int(0.05 * SR)
    if len(m) < h:
        return -120
    c = np.concatenate([[0.0], np.cumsum(m ** 2)])
    lo = np.clip(np.arange(len(m)) - h // 2, 0, len(m))
    hi = np.clip(np.arange(len(m)) - h // 2 + h, 0, len(m))
    env = np.sqrt(np.maximum(c[hi] - c[lo], 0) / h)
    sel = env > env.max() * 10 ** (floor / 20)
    if not sel.any():
        return -120
    xx = x[:, sel] if np.ndim(x) == 2 else x[sel]
    return 20 * np.log10(np.sqrt(np.mean(xx ** 2)) + 1e-12)


demos.active_db = _active_db


def declick(x, ratio=10.0, floor=0.004, half=0.0007):
    """Repair only the few spikes that stand far out from their surroundings: a straight line across 1.4 ms"""
    d = np.abs(np.diff(x, 2))
    env = np.sqrt(np.convolve(d ** 2, np.ones(441) / 441, 'same')) + 1e-9
    hits = np.where((d / env > ratio) & (d > floor))[0]
    y, h, done = x.copy(), int(half * SR), -1
    for i in hits:
        if i <= done or i < h or i + h + 2 >= len(y):
            continue
        a, b = i - h, i + h + 2
        y[a:b] = np.linspace(y[a], y[b], b - a)
        done = b
    return y


def words(who):
    """The designed voices: repo names first, then the names they had when generated"""
    old = {'receptionist': 'design_receptionist_1', 'door': 'design_door_2', 'you': 'design_you_0'}[who]
    if os.path.exists(V + who + '.mp3'):
        return Words(who + '.mp3', who + '.timing.json')
    return Words(old + '.mp3', old + '.stt.json')


class Crowd:
    """The text-to-dialogue take: one line per stranger, plus character timings"""

    def __init__(self):
        self.x = declick(vt.read(V + 'crowd.mp3'))
        p = V + ('crowd.timing.json' if os.path.exists(V + 'crowd.timing.json') else 'crowd.json')
        d = json.load(open(p))
        al = d['alignment']
        self.text, self.st, self.en = ''.join(al['characters']), al['character_start_times_seconds'], al['character_end_times_seconds']
        self.lines = []
        for sg in d['voice_segments']:
            c = vox.cut(self.x, sg['start_time_seconds'], min(len(self.x) / SR, sg['end_time_seconds'] + 0.05), 0.004, 0.05)
            self.lines.append((c, onset(c)))

    def word(self, w, post=0.03):
        i = self.text.index(w)
        return vox.cut(self.x, self.st[i] - 0.02, self.en[i + len(w) - 1] + post, 0.003, 0.012)


# ------------------------------------------------------------------ song object with sections, sweeps and drop-outs
class Full(demos.Song):
    def __init__(self, bpm, bars, swing=0.0):
        super().__init__(bpm, bars, swing)
        self.secs, self.sweeps, self.mutes, self.cache, self.levels = [], [], [], {}, []

    def section(self, name, bar):
        self.secs.append((name, bar))

    def _memo(self, key, make):
        if key not in self.cache:
            self.cache[key] = make()
        return self.cache[key]

    def chord(self, bus, beat, notes, dur, kind='saw', voices=3, spread=0.008, cutoff=(2500, 500), decay=0.12,
              gain=1.0, verb=0.0, res=0.2, attack=0.004, release=0.06):
        def make():
            n = int(dur * SR)
            y = np.zeros(n)
            for m in notes:
                y += gb.voice(kind, m, dur, voices, spread)[:n]
            t = gb.t_(n)
            y = gb.svf(y / len(notes), cutoff[1] + (cutoff[0] - cutoff[1]) * np.exp(-t / decay), res)
            e = np.minimum(t / attack, 1)
            r = int(release * SR)
            e[-r:] *= np.linspace(1, 0, r)
            y = y * e
            return y, gb.widen(y, 9, 0.6)
        y, st = self._memo(('chord', tuple(notes), round(dur, 4), kind, voices, spread, cutoff, decay, res, attack, release), make)
        self.add(bus, beat, st, gain)
        if verb:
            self.add('mrev', beat, y, gain * verb)

    def keys(self, bus, beat, notes, dur, gain=1.0, verb=0.3, bright=1.0):
        def make():
            n = int(dur * SR)
            y = sum(gb.fm_keys(m, dur, bright) for m in notes) / len(notes)
            r = int(0.08 * SR)
            y[-r:] *= np.linspace(1, 0, r)
            return y, gb.widen(y, 7, 0.5)
        y, st = self._memo(('keys', tuple(notes), round(dur, 4), bright), make)
        self.add(bus, beat, st, gain)
        if verb:
            self.add('mrev', beat, y, gain * verb)

    def bass(self, beat, m, dur, kind='saw', cutoff=(1200, 220), decay=0.06, res=0.35, drive=1.8, sub=0.6,
             gain=1.0, glide_from=None, bus='bass'):
        def make():
            n = int(dur * SR)
            y = gb.voice(kind, m, dur, 1, 0, glide_from)[:n]
            t = gb.t_(n)
            y = gb.svf(y, cutoff[1] + (cutoff[0] - cutoff[1]) * np.exp(-t / decay), res)
            s_ = np.sin(2 * np.pi * np.cumsum(np.full(n, gb.hz(m))) / SR)
            y = gb.sat(y + sub * s_, drive)
            e = np.minimum(t / 0.003, 1)
            r = min(int(0.03 * SR), n // 3)
            e[-r:] *= np.linspace(1, 0, r)
            return y * e
        self.add(bus, beat, self._memo(('bass', m, round(dur, 4), kind, cutoff, decay, res, drive, sub, glide_from), make), gain)

    def kit(self, bar0, bars, parts):
        for snd, steps, gain, pan, mark in parts:
            self.pat('drums', snd, steps, bars, bar0, gain, pan, mark)

    def fill(self, bar, snd, gain=0.55, steps=(10, 12, 13, 14, 15)):
        for k, st in enumerate(steps):
            self.add('drums', bar * 4 + st / 4, snd, gain * (0.6 + 0.1 * k))

    def build(self, bar0, bars, snd, gap=0.5, hp=900, rise=True, crash=True, buses=('drums', 'bass', 'music', 'fx')):
        """Snare roll that speeds up, a riser, a high-pass sweep on the music, then silence before the drop"""
        b0, b1 = bar0 * 4, (bar0 + bars) * 4
        beat = b0
        while beat < b1 - gap - 1e-9:
            left = b1 - beat
            step = 1.0 if left > 8 else 0.5 if left > 4 else 0.25 if left > 1.5 else 0.125
            self.add('drums', beat, snd, 0.22 + 0.6 * (beat - b0) / (b1 - b0))
            beat += step
        if rise:
            self.add('fx', b0, gb.riser((b1 - b0) * self.beat), 0.8)
        if hp:
            self.sweeps.append(('music', b0, b1 - gap, 30, hp, 'hp'))
        if gap:
            self.mutes.append((buses, b1 - gap, b1))
        if crash:
            self.add('fx', b1, gb.crash(), 0.6)

    def lead(self, beat, clip, gain=1.0, verb=0.25, dly=0.25, dbl=0.55, third=None, key=0, scale='minor', pan_third=0.3):
        """A sung line with its double, and optionally a harmony a third away, tuned into the key"""
        y, ld = clip
        self.vocal(beat, (y, ld), gain, 0, verb, dly)
        if dbl:
            d = self._memo(('dbl', id(y)), lambda: vox.double(vox.chain(y)))
            self.vocal(beat, (d, ld), dbl, processed=True)
        if third is not None:
            h = self._memo(('third', id(y), third), lambda: vox.autotune(vox.shift(y, third), key, scale))
            self.vocal(beat, (h, ld), 0.45, pan_third, verb * 0.8)

    def chops(self, beat0, items, chops, formant='preserved', gain=1.0, verb=0.1, dly=0.0, pan=0.0, stretch=1.0):
        """items: (step, chop name, midi note, length in steps); each chop is pitched to its note"""
        for step, name, m, length in items:
            def make(name=name, m=m, length=length):
                c = chops[name]
                med = vox.median_midi(c)
                y = vox.shift(c, 0 if np.isnan(med) else m - med, formant)
                y = y[:int(length * stretch * self.beat / 4 * SR)].copy()
                r = min(int(0.012 * SR), len(y) // 3)
                y[-r:] *= np.linspace(1, 0, r)
                return y
            y = self._memo(('chop', name, m, length, formant, stretch), make)
            self.vocal(beat0 + step * stretch / 4, (y, 0.0), gain, pan, verb, dly)

    def level(self, b0, b1, db, buses=('music', 'mrev', 'drums', 'bass')):
        """Turn some buses down for a stretch, e.g. a breakdown, so the drop that follows lands"""
        self.levels.append((b0, b1, db, buses))

    def finish(self, **mix):
        for bus, b0, b1, f0, f1, mode in self.sweeps:
            if bus not in self.buses:
                continue
            i0, i1 = int(self.time(b0) * SR), min(int(self.time(b1) * SR), self.n)
            cut = f0 * (f1 / f0) ** (np.arange(i1 - i0) / max(1, i1 - i0 - 1))
            for c in range(2):
                self.buses[bus][c, i0:i1] = gb.svf(self.buses[bus][c, i0:i1], cut, 0.15, mode)
        r = int(0.005 * SR)
        for buses, b0, b1 in self.mutes:
            i0, i1 = int(self.time(b0) * SR), int(self.time(b1) * SR)
            g = np.ones(self.n)
            g[i0 - r:i0] = np.linspace(1, 0, r)
            g[i0:i1 - r] = 0
            g[i1 - r:i1] = np.linspace(0, 1, r)
            for b in buses:
                if b in self.buses:
                    self.buses[b] *= g
        for b0, b1, db, buses in self.levels:
            i0, i1, r = int(self.time(b0) * SR), int(self.time(b1) * SR), int(self.beat * 0.5 * SR)
            g = np.ones(self.n)
            g[i0:i1] = 10 ** (db / 20)
            g[i0:i0 + r] = np.linspace(1, 10 ** (db / 20), r)
            g[i1 - r:i1] = np.linspace(10 ** (db / 20), 1, r)
            for b in buses:
                if b in self.buses:
                    self.buses[b] *= g
        if os.environ.get('NLB_STEMS'):
            os.makedirs(os.environ['NLB_STEMS'], exist_ok=True)
            for b, x in self.buses.items():
                gb.write(os.path.join(os.environ['NLB_STEMS'], b + '.wav'), x)
        return mixdown(self, **mix)


def tuned(h, a, b, key, scale, amount=1.0, pre=0.05, post=0.35):
    y, ld = h.range(a, b, pre, post)
    return vox.autotune(y, key, scale, amount), ld


def phone(c):
    return vox.phone(c[0]), c[1]


# ------------------------------------------------------------------ 1 Out of Office: tech house, 126, A minor, 92 bars
def out_of_office():
    s = Full(126, 92)
    h = Her('01_out_of_office')
    r = words('receptionist')
    k, cl, oh, ch, sh, rm, sn = gb.kick('house'), gb.clap(), gb.hat(True), gb.hat(), gb.shaker(), gb.rim(), gb.snare('house')
    C = {'Am9': [N('A3'), N('C4'), N('E4'), N('G4'), N('B4')], 'Fmaj9': [N('F3'), N('A3'), N('C4'), N('E4'), N('G4')],
         'Dm9': [N('D3'), N('F3'), N('A3'), N('C4'), N('E4')], 'Em7': [N('E3'), N('G3'), N('B3'), N('D4'), N('G4')]}
    root = {'Am9': N('A1'), 'Fmaj9': N('F1')}
    groove = [(k, 'x...x...x...x...', 1.0, 0, 'kick'), (sh, 'oxoxoxoxoxoxoxox', 0.35, 0.2, None)]
    full = groove + [(cl, '....x.......x...', 0.8, 0, None), (oh, '..x...x...x...x.', 0.5, 0.1, None),
                     (ch, 'xoxoxoxoxoxoxoxo', 0.25, -0.15, None), (rm, '...x..x....x..x.', 0.4, -0.3, None)]

    def stabs(bar0, bars, gain=0.6):
        for bar in range(bar0, bar0 + bars):
            for step in (3, 10):
                s.chord('music', bar * 4 + step / 4, C['Am9' if bar % 2 == 0 else 'Fmaj9'], 0.22, 'saw', 3, 0.01, (3200, 500), 0.07, gain, 0.35, 0.3)

    def bassline(bar0, bars):
        for bar in range(bar0, bar0 + bars):
            rt = root['Am9' if bar % 2 == 0 else 'Fmaj9']
            for step, m in [(2, rt), (6, rt), (7, rt + 12), (10, rt), (14, rt if bar % 2 == 0 else N('G1'))]:
                s.bass(bar * 4 + step / 4, m, 0.2)

    # intro: the auto-reply on the phone, the club behind a closed door that opens over 16 bars
    s.section('Intro', 0)
    s.kit(0, 8, groove + [(rm, '...x.......x..x.', 0.35, -0.3, None)])
    s.kit(8, 8, full)
    for bar in (0, 2, 4, 6):
        s.chord('music', bar * 4, C['Am9'], s.bar * 2, 'saw', 5, 0.012, (1100, 700), 1.0, 0.4, 0.5, 0.3, 0.6)
    stabs(8, 8, 0.45)
    s.sweeps += [('drums', 0, 64, 300, 18000, 'lp'), ('music', 32, 64, 500, 18000, 'lp')]
    s.vocal(0.5, phone(r.clip(0, 4)), 0.9, 0, 0.15, processed=True)
    s.vocal(8.25, phone(r.clip(5, 11)), 0.9, 0, 0.15, processed=True)
    s.vocal(16.25, phone(r.clip(12, 15)), 0.9, 0, 0.15, processed=True)
    s.vocal(24.5, phone(r.clip(16, 16)), 0.9, 0, 0.4, 0.3, processed=True)
    s.add('fx', 56, gb.riser(s.bar * 2), 0.8)
    s.vocal(62.5, h.clip('Out of office', 2), 0.8, 0, 0.6)
    s.add('fx', 64, gb.crash(), 0.6)

    sung = tuned(h, h.span('Out of office', 3)[0], h.span('mind', 3)[1], 9, 'minor', post=0.3)
    a0, of = h.span('Out of office', 1)[0], h.span('office', 1)
    ch_ = {'out of': vox.cut(h.x, a0 - 0.02, of[0] - 0.01, 0.003, 0.01), 'office': vox.cut(h.x, of[0] - 0.02, of[1] + 0.1, 0.003, 0.03)}
    riff = [(0, 'out of', N('A3'), 2), (2, 'out of', N('C4'), 2), (4, 'out of', N('E4'), 2), (6, 'office', N('D4'), 6),
            (12, 'out of', N('C4'), 2), (14, 'out of', N('A3'), 2)]
    riff2 = [(0, 'out of', N('E4'), 2), (2, 'out of', N('G4'), 2), (4, 'out of', N('A4'), 2), (6, 'office', N('G4'), 6),
             (12, 'out of', N('E4'), 2), (14, 'out of', N('C4'), 2)]

    def hook_block(b):          # 8 bars of hook, starting at beat b
        s.vocal(b + 0.5, h.clip('Out of office', 0), 1.0, 0, 0.15)
        s.vocal(b + 4.5, h.clip('out of my mind', 0, post=0.3), 1.0, 0, 0.2, 0.4)
        s.lead(b + 8, sung)
        s.chops(b + 16, riff, ch_, verb=0.15, dly=0.2)
        s.vocal(b + 20.5, h.clip('Out of my mind', 2, post=0.3), 1.0, 0, 0.3, 0.45)
        s.lead(b + 24, sung, third=3, key=9)

    # drop 1
    s.section('Drop', 16)
    s.kit(16, 16, full)
    stabs(16, 16)
    bassline(16, 16)
    hook_block(64)
    s.chops(96, riff2, ch_, gain=0.8, verb=0.2, dly=0.25)
    s.vocal(104.5, h.clip('Out of office... out of my mind', 0, post=0.3), 0.95, 0, 0.2, 0.3)
    s.vocal(125.0, h.clip('Out of office', 2, post=0.4), 0.8, 0, 0.7, 0.4)
    s.fill(31, sn)
    # groove: the receptionist stuck on repeat, the riff answering her
    s.section('Groove', 32)
    s.kit(32, 16, full)
    stabs(40, 8)
    bassline(32, 16)
    ty = phone(r.clip(0, 1, post=0.05))
    for b_ in (128.0, 129.0):
        s.vocal(b_, ty, 0.9, 0, 0.1, 0.2, processed=True)
    s.vocal(130.0, phone(r.clip(0, 4)), 0.9, 0, 0.15, 0.2, processed=True)
    s.chops(144, riff, ch_, verb=0.15, dly=0.2)
    s.vocal(160.5, h.clip('Out of office... out of my mind', 1, post=0.3), 1.0, 0, 0.2, 0.3)
    s.chops(176, riff2, ch_, verb=0.15, dly=0.2)
    s.vocal(184.5, h.clip('Out of my mind', 2, post=0.3), 1.0, 0, 0.3, 0.45)
    s.fill(47, sn)
    # breakdown: no kick, the chords open, the sung line alone
    s.section('Breakdown', 48)
    s.pat('drums', sh, 'oxoxoxoxoxoxoxox', 8, 48, 0.3, 0.2)
    for i, c in enumerate(['Am9', 'Fmaj9', 'Dm9', 'Em7']):
        s.chord('music', 192 + i * 8, C[c], s.bar * 2, 'saw', 5, 0.012, (1600, 800), 1.0, 0.5, 0.6, 0.3, 0.4)
    s.level(192, 224, -4.0)
    s.lead(192, sung, verb=0.5, dly=0.35)
    s.lead(208, sung, verb=0.5, dly=0.35, third=3, key=9)
    s.section('Build', 56)
    s.build(56, 4, sn)
    s.kit(56, 3, [(k, 'x...x...x...x...', 0.8, 0, 'kick')])
    s.vocal(224.25, phone(r.clip(12, 15)), 0.9, 0, 0.2, 0.3, processed=True)
    s.vocal(230.5, phone(r.clip(16, 16)), 0.9, 0, 0.3, 0.3, processed=True)
    s.vocal(237.5, h.clip('Out of my mind', 2, post=0.2), 1.05, 0, 0.3, 0.3)
    # drop 2: everything, with the harmony
    s.section('Drop 2', 60)
    s.kit(60, 16, full + [(oh, 'x.x.x.x.x.x.x.x.', 0.22, -0.25, None)])
    stabs(60, 16, 0.7)
    for b in (60, 68):
        s.add('fx', b * 4, gb.crash(), 0.5)
    bassline(60, 16)
    s.lead(240, sung, third=3, key=9)
    s.vocal(256.5, h.clip('Out of office', 0), 1.0, 0, 0.15)
    s.vocal(260.5, h.clip('out of my mind', 0, post=0.3), 1.0, 0, 0.2, 0.4)
    s.chops(272, riff, ch_, verb=0.15, dly=0.2)
    s.chops(272, riff2, ch_, gain=0.45, verb=0.2, pan=0.35)
    s.vocal(276.5, h.clip('Out of my mind', 2, post=0.3), 1.0, 0, 0.3, 0.45)
    s.lead(288, sung, third=3, key=9)
    s.fill(75, sn)
    # outro: the door closes again; she'll be back on Monday
    s.section('Outro', 76)
    s.kit(76, 16, full)
    bassline(76, 8)
    s.chops(320, riff, ch_, gain=0.7, verb=0.3, dly=0.35)
    s.sweeps += [('drums', 336, 368, 18000, 300, 'lp')]
    s.vocal(344.5, phone(r.clip(17, 21)), 0.9, 0, 0.3, 0.3, processed=True)
    s.vocal(358.5, h.clip('Out of office', 2, post=0.4), 0.8, 0, 0.8, 0.5)
    return s


# ------------------------------------------------------------------ 2 Golden Hour: moombahton, 105, B minor, 76 bars
def golden_hour():
    s = Full(105, 76)
    h = Her('02_golden_hour')
    prog = ['Bm', 'G', 'D', 'A']
    C = {'Bm': [N('B3'), N('D4'), N('F#4')], 'G': [N('G3'), N('B3'), N('D4')], 'D': [N('D4'), N('F#4'), N('A4')],
         'A': [N('A3'), N('C#4'), N('E4')]}
    R = {'Bm': N('B1'), 'G': N('G1'), 'D': N('D2'), 'A': N('A1')}
    k, sn, sh, rm, tm = gb.kick('moom'), gb.snare('house'), gb.shaker(), gb.rim(), gb.tom(210)
    dembow = [(k, 'x...x...x...x...', 1.0, 0, 'kick'), (sn, '...x..x....x..x.', 0.65, 0, None),
              (rm, '...x..x....x..x.', 0.3, 0.3, None), (sh, 'x.x.x.x.x.x.x.x.', 0.35, -0.25, None)]

    def music(bar0, bars, arp=True, pad=True, bass=None):
        for bar in range(bar0, bar0 + bars):
            c = prog[bar % 4]
            if arp:
                notes = C[c] + [C[c][0] + 12, C[c][1] + 12]
                for st in range(8):
                    y = s._memo(('pl', notes[[0, 2, 1, 3, 2, 4, 3, 1][st]]), lambda m=notes[[0, 2, 1, 3, 2, 4, 3, 1][st]]: gb.pluck(m, 0.4, 0.8) * np.r_[np.ones(int(0.32 * SR)), np.linspace(1, 0, int(0.4 * SR) - int(0.32 * SR))])
                    s.add('music', bar * 4 + st / 2, gb.widen(y, 6, 0.5), 0.45)
                    s.add('mrev', bar * 4 + st / 2, y, 0.1)
            if pad:
                s.chord('music', bar * 4, C[c], s.bar, 'saw', 5, 0.012, (1500, 1100), 1.0, 0.35, 0.2, 0.08, 0.2)
            if bass == 'drop':
                for st, l in [(0, 3), (6, 2), (8, 3), (14, 2)]:
                    s.bass(bar * 4 + st / 4, R[c], l * s.beat / 4 * 1.6, 'sine', (900, 300), 0.08, 0.1, 2.0, 0.8)
            elif bass == 'long':
                s.bass(bar * 4, R[c], s.bar * 0.9, 'sine', (500, 300), 0.2, 0.1, 1.5, 0.8, 0.7)

    sp = lambda w: h.sub('Meet me at golden hour', 1, w)
    gol = (sp('gol')[0], sp('golden')[0] + (sp('golden')[1] - sp('golden')[0]) * 0.5)
    me = h.sub('Meet me at golden hour', 1, 'me', 1)
    cx = {'meet': vox.cut(h.x, sp('meet')[0] - 0.02, sp('meet')[1] + 0.03, 0.003, 0.01),
          'me': vox.cut(h.x, me[0] - 0.01, me[1] + 0.03, 0.003, 0.01),
          'gol': vox.cut(h.x, gol[0] - 0.02, gol[1], 0.003, 0.01),
          'den': vox.cut(h.x, gol[1], sp('golden')[1] + 0.02, 0.003, 0.01),
          'hour': vox.cut(h.x, sp('hour')[0] - 0.01, sp('hour')[1] + 0.25, 0.003, 0.05)}
    A = [(0, 'gol', N('F#5'), 2), (2, 'den', N('F#5'), 2), (4, 'hour', N('E5'), 4), (8, 'gol', N('D5'), 2),
         (10, 'den', N('E5'), 2), (12, 'hour', N('B4'), 4)]
    B = [(0, 'meet', N('D5'), 2), (2, 'me', N('E5'), 1), (3, 'gol', N('F#5'), 3), (6, 'den', N('A5'), 2), (8, 'hour', N('F#5'), 6)]
    A2 = [(0, 'gol', N('A5'), 2), (2, 'den', N('A5'), 2), (4, 'hour', N('F#5'), 4), (8, 'gol', N('E5'), 2),
          (10, 'den', N('F#5'), 2), (12, 'hour', N('D5'), 4)]
    B2 = [(0, 'meet', N('E5'), 2), (2, 'me', N('F#5'), 1), (3, 'gol', N('A5'), 3), (6, 'den', N('B5'), 2), (8, 'hour', N('A5'), 6)]

    def lead_bars(bar0, pats):
        for i, p in enumerate(pats):
            s.chops((bar0 + i) * 4, p, cx, formant='shifted', gain=0.95, verb=0.15, dly=0.15 + 0.05 * (i % 2))

    sung = tuned(h, *h.span('Meet me at golden hour', 1), 11, 'minor', post=0.4)
    french = h.clip("À l'heure dorée", 0, post=0.4)
    s.section('Intro', 0)
    music(0, 8, pad=True)
    s.pat('drums', sh, 'x.x.x.x.x.x.x.x.', 4, 4, 0.3, -0.25)
    s.vocal(4.0, french, 0.75, 0, 0.6, 0.4)
    s.vocal(18.5, h.clip('Meet me at golden hour', 0, post=0.3), 1.0, 0, 0.3, 0.3)
    s.add('fx', 28, gb.riser(s.bar), 0.6)
    s.section('Verse', 8)
    s.kit(8, 8, dembow)
    music(8, 8, arp=True, pad=False, bass='long')
    s.vocal(40.5, h.clip('Meet me... at golden hour', 0, post=0.3), 1.0, 0, 0.25, 0.35)
    s.vocal(56.0, french, 0.7, 0, 0.5, 0.5)
    s.pat('drums', tm, '.............x.x', 1, 15, 0.4, 0.2)
    s.section('Pre-drop', 16)
    s.kit(16, 6, dembow)
    music(16, 8, arp=True, pad=True, bass='long')
    s.lead(64.5, sung, verb=0.3, dly=0.2)
    s.lead(80.5, sung, verb=0.3, dly=0.2, third=-3, key=11)
    s.build(22, 2, sn, hp=600)
    s.section('Drop', 24)
    s.kit(24, 16, dembow)
    music(24, 16, arp=False, pad=True, bass='drop')
    lead_bars(24, [A, B, A, B, A, B, A2, B2, A, B, A, B, A2, B2])
    s.lead(152.5, sung, verb=0.3, dly=0.3)
    s.pat('drums', tm, '.............x.x', 1, 39, 0.4, 0.2)
    s.section('Break', 40)
    music(40, 8, arp=True, pad=True)
    s.pat('drums', sh, 'x.x.x.x.x.x.x.x.', 8, 40, 0.3, -0.25)
    s.vocal(160.0, french, 0.75, 0, 0.7, 0.6)
    s.vocal(176.5, h.clip('Meet me... at golden hour', 0, post=0.3), 1.0, 0, 0.35, 0.35)
    s.section('Build', 48)
    s.kit(48, 6, [(k, 'x...x...x...x...', 0.8, 0, 'kick'), (sh, 'x.x.x.x.x.x.x.x.', 0.35, -0.25, None)])
    music(48, 8, arp=True, pad=True, bass='long')
    s.lead(192.5, sung, verb=0.35, dly=0.25)
    s.lead(208.5, sung, verb=0.35, dly=0.25, third=-3, key=11)
    s.build(54, 2, sn, hp=600)
    s.section('Drop 2', 56)
    s.kit(56, 16, dembow)
    music(56, 16, arp=False, pad=True, bass='drop')
    lead_bars(56, [A, B, A, B, A2, B2, A2, B2])
    s.lead(256.5, sung, verb=0.3, dly=0.3, third=-3, key=11)
    lead_bars(66, [A, B, A2, B2, A, B])
    s.section('Outro', 72)
    music(72, 4, arp=True, pad=True)
    s.vocal(292.0, french, 0.8, 0, 0.8, 0.6)
    return s


# ------------------------------------------------------------------ 3 Plus One: UK garage / bassline, 132, F# minor, 88 bars
def plus_one():
    s = Full(132, 88, swing=0.16)
    h = Her('03_plus_one')
    d = words('door')
    C = {'F#m7': [N('F#3'), N('A3'), N('C#4'), N('E4')], 'Dmaj7': [N('D3'), N('F#3'), N('A3'), N('C#4')],
         'E': [N('E3'), N('G#3'), N('B3'), N('E4')], 'C#m7': [N('C#3'), N('E3'), N('G#3'), N('B3')]}
    R = {'F#m7': N('F#1'), 'Dmaj7': N('D1'), 'E': N('E1'), 'C#m7': N('C#2')}
    prog = ['F#m7', 'Dmaj7', 'E', 'C#m7']
    k, sn, cl, ch, oh, rm = gb.kick('house'), gb.snare('house'), gb.clap(), gb.hat(), gb.hat(True), gb.rim()
    two = [(k, 'x.........x.....', 1.0, 0, 'kick'), (sn, '....x.......x...', 0.7, 0, None), (cl, '....x.......x...', 0.6, 0, 'duck'),
           (ch, '.xoxx.ox.xoxx.ox', 0.35, 0.2, None), (oh, '..............x.', 0.35, -0.2, None), (rm, '...x.....x....x.', 0.35, -0.35, None)]
    no_kick = two[1:]

    def outside(bar0, bars):
        s.pat('inside', k, 'x...x...x...x...', bars, bar0, 1.0)
        for bar in range(bar0, bar0 + bars):
            s.bass(bar * 4, R[prog[bar % 4]] + 12, s.bar * 0.9, 'square', (600, 300), 0.2, 0.2, 1.5, 0.5, bus='inside')

    def bassline(bar0, bars, up=0):
        for bar in range(bar0, bar0 + bars):
            r0 = R[prog[bar % 4]] + up
            for st, m, l in [(0, r0 + 12, 3), (3, r0, 2), (6, r0 + 12, 2), (8, r0 + 24, 1), (10, r0 + 12, 3), (14, r0 + 19, 2)]:
                s.bass(bar * 4 + st / 4, m, l * s.beat / 4 * 1.1, 'square', (1800, 260), 0.07, 0.45, 2.2, 0.55)

    def stabs(bar0, bars, gain=0.55):
        for bar in range(bar0, bar0 + bars):
            for st in (2, 7, 11):
                s.chord('music', bar * 4 + st / 4, C[prog[bar % 4]], 0.2, 'square', 2, 0.006, (2400, 700), 0.06, gain, 0.25, 0.2)

    door = lambda i0, i1: (vox.chain(d.clip(i0, i1)[0], air=1.0), d.clip(i0, i1)[1])
    chant_a = h.clip("Plus one. Plus one. You're my plus one", 0, post=0.25)
    chant_b = h.clip("Plus one... plus one... you're my plus one", 0, post=0.25)

    def chant(beat, c):
        s.vocal(beat, c, 1.0, 0, 0.15, 0.2)
        g = s._memo(('gang', id(c[0])), lambda: vox.double(vox.chain(c[0]), 12, (18, 27), 0.6) + 0.35 * np.stack([vox.chain(vox.shift(c[0], -12))] * 2))
        s.vocal(beat, (g, c[1]), 0.6, processed=True)

    pa = h.idx('Plus one... plus one')
    p1, o1 = h.span('plus', 0, pa), h.span('one', 0, pa)
    cx = {'plus': vox.cut(h.x, p1[0] - 0.02, p1[1] + 0.02, 0.003, 0.01), 'one': vox.cut(h.x, o1[0] - 0.02, o1[1] + 0.08, 0.003, 0.02)}
    riff = [(0, 'plus', N('F#4'), 2), (2, 'one', N('A4'), 2), (4, 'plus', N('C#5'), 2), (6, 'one', N('B4'), 3),
            (10, 'plus', N('A4'), 2), (12, 'one', N('F#4'), 4)]
    riff_hi = [(0, 'plus', N('C#5'), 2), (2, 'one', N('E5'), 2), (4, 'plus', N('F#5'), 2), (6, 'one', N('E5'), 3),
               (10, 'plus', N('C#5'), 2), (12, 'one', N('A4'), 4)]
    yrmpo = lambda occ, post=0.3: h.clip("you're my plus one", occ, post=post)

    def drop(bar0, bars):
        s.kit(bar0, bars, two)
        bassline(bar0, bars)
        stabs(bar0, bars)
        for b in range(bar0, bar0 + bars, 8):
            B = b * 4
            j = ((b - bar0) // 8) % 2
            chant(B, chant_a if j == 0 else chant_b)
            s.chops(B + 16, riff, cx, gain=0.95, verb=0.12, dly=0.2)
            s.vocal(B + 24.5, yrmpo(j), 1.0, 0, 0.2, 0.35)
            s.fill(b + 7, sn)

    # outside the club: the door
    s.section('Outside', 0)
    outside(0, 8)
    s.vocal(0.5, door(0, 0), 1.0, -0.15, 0.12, processed=True)
    s.vocal(3.0, h.clip("I'm the plus one", 0), 1.0, 0.15, 0.12)
    s.vocal(6.0, door(1, 5), 1.0, -0.15, 0.12, processed=True)
    s.vocal(10.0, door(6, 8), 1.0, -0.15, 0.12, processed=True)
    a = h.span('plus one', 0)[1] + 0.12
    s.vocal(12.75, h.range(a, h.span('Hers', 0)[1], 0.0, 0.2), 1.0, 0.15, 0.12)
    s.vocal(18.0, door(9, 9), 1.0, -0.15, 0.12, processed=True)
    s.vocal(22.0, door(10, 12), 1.0, -0.15, 0.2, processed=True)
    s.add('fx', 24, gb.riser(s.bar * 2, 500, 12000), 0.7)
    s.add('fx', 32, gb.crash(), 0.55)
    # inside
    s.section('Drop', 8)
    drop(8, 16)
    s.section('Verse', 24)
    s.kit(24, 4, no_kick)
    s.kit(28, 12, two)
    bassline(24, 16)
    stabs(32, 8, 0.45)
    s.vocal(96.5, door(13, 16), 1.0, -0.15, 0.25, 0.3, processed=True)
    s.chops(104, riff, cx, gain=0.9, verb=0.15, dly=0.25)
    s.vocal(112.5, h.clip("I'm the plus one", 0), 1.0, 0.1, 0.2, 0.35)
    s.chops(120, riff_hi, cx, gain=0.85, verb=0.15, dly=0.25)
    s.chops(136, riff, cx, gain=0.9, verb=0.15, dly=0.2)
    s.vocal(140.5, yrmpo(1), 1.0, 0, 0.2, 0.35)
    s.chops(152, riff_hi, cx, gain=0.85, verb=0.15, dly=0.25)
    s.fill(39, sn)
    s.section('Breakdown', 40)
    for i in range(6):
        c = prog[(40 + i) % 4]
        s.chord('music', 160 + i * 4, C[c], s.bar, 'saw', 5, 0.012, (1400, 900), 1.0, 0.45, 0.6, 0.3, 0.3)
    s.level(160, 184, -2.5)
    s.vocal(160.0, chant_b, 1.0, 0, 0.5, 0.35)
    s.chops(176, riff, cx, gain=0.9, verb=0.5, dly=0.3, stretch=2)
    s.build(46, 2, sn, hp=700)
    s.vocal(188.25, door(10, 12), 1.0, 0, 0.2, 0.2, processed=True)
    s.section('Drop 2', 48)
    drop(48, 24)
    for b in (56, 64):
        s.chops(b * 4 + 16, riff_hi, cx, gain=0.45, verb=0.2, pan=0.35)
    # outro: the door shuts behind us, and the next one's already waiting
    s.section('Outro', 72)
    s.kit(72, 8, two)
    bassline(72, 8)
    s.chops(304, riff, cx, gain=0.8, verb=0.3, dly=0.3)
    s.sweeps += [(b, 304, 320, 18000, 220, 'lp') for b in ('drums', 'bass', 'music')]
    outside(80, 8)
    s.vocal(328.5, door(17, 17), 1.0, -0.15, 0.15, processed=True)
    s.vocal(336.5, door(18, 18), 1.0, -0.15, 0.3, 0.2, processed=True)
    ins = s.buses.pop('inside')
    i8, i80 = int(s.time(32) * SR), int(s.time(320) * SR)
    cut = np.concatenate([np.full(int(s.time(24) * SR), 220.0), 220 * (12000 / 220) ** (np.arange(i8 - int(s.time(24) * SR)) / (i8 - int(s.time(24) * SR)))])
    amb = np.zeros_like(ins)
    for c in range(2):
        amb[c, :i8] = gb.svf(gb.svf(ins[c, :i8], cut, 0.1), cut, 0.1)
        amb[c, i80:] = gb.svf(gb.svf(ins[c, i80:], 220, 0.1), 220, 0.1)
    f = int(0.02 * SR)
    amb[:, i8 - f:i8] *= np.linspace(1, 0, f)
    s.buses['amb'] = amb
    return s


# ------------------------------------------------------------------ 4 Can't Hear You: drum & bass, 174, E minor, 112 bars
def cant_hear_you():
    s = Full(174, 112)
    h = Her('04_cant_hear_you')
    y = words('you')
    k, sn, ch, oh, sh = gb.kick('dnb'), gb.snare('dnb'), gb.hat(), gb.hat(True), gb.shaker()
    pad = [N('E3'), N('G3'), N('B3'), N('D4'), N('F#4')]
    KC = {'Em9': [N('E3'), N('G3'), N('B3'), N('D4'), N('F#4')], 'Cmaj7': [N('C3'), N('E3'), N('G3'), N('B3')],
          'G': [N('G3'), N('B3'), N('D4'), N('F#4')], 'D': [N('D3'), N('F#3'), N('A3'), N('E4')]}
    roll = [(k, 'x.........x.....', 1.0, 0, 'kick'), (sn, '....x.......x...', 0.95, 0, 'duck'), (sn, '.......o.o....o.', 0.3, 0, None),
            (ch, '..x...x...x...x.', 0.4, 0.2, None), (sh, 'xoxoxoxoxoxoxoxo', 0.25, -0.2, None), (oh, '..............x.', 0.3, 0.3, None)]
    lfo = lambda n: 700 + 450 * np.sin(2 * np.pi * 0.7 * gb.t_(n))

    def reese(bar0, seq):
        bar = bar0
        for m, l in seq:
            def make(m=m, l=l):
                n = int(l * s.bar * SR)
                r = gb.svf(gb.voice('saw', m, l * s.bar, 2, 0.011)[:n], lfo(n), 0.3)
                z = gb.sat(r * 1.4 + np.sin(2 * np.pi * gb.hz(m) * gb.t_(n)) * 0.7, 2.4)
                z[-int(0.02 * SR):] *= np.linspace(1, 0, int(0.02 * SR))
                return z
            s.add('bass', bar * 4, s._memo(('reese', m, l), make), 1.0)
            bar += l

    seq1 = [(N('E1'), 2), (N('G1'), 1), (N('D1'), 1), (N('E1'), 2), (N('C1'), 1), (N('D1'), 1)]
    seq2 = [(N('C1'), 2), (N('D1'), 2), (N('E1'), 2), (N('G1'), 1), (N('D1'), 1)]

    def drop(bar0, bars, seqs):
        s.kit(bar0, bars, roll)
        for b in range(bar0 + 1, bar0 + bars, 2):
            s.pat('drums', k, '..x.............', 1, b, 0.6)
        for b in range(bar0, bar0 + bars, 8):
            reese(b, seqs[((b - bar0) // 8) % len(seqs)])
            s.fill(b + 7, sn, 0.5)
        for b in range(bar0, bar0 + bars, 2):
            s.chord('music', b * 4, [N('E4'), N('G4'), N('B4'), N('D5')], s.bar * 2, 'saw', 5, 0.012, (1200, 900), 1.0, 0.4, 0.2, 0.3, 0.3)

    you = lambda i0, i1, pre=0.05: (vox.chain(y.clip(i0, i1, pre)[0]), y.clip(i0, i1, pre)[1])
    sung = tuned(h, *h.span("I can't hear you, but I feel you", 0), 4, 'minor')
    si = h.idx("I CAN'T HEAR YOU")
    cant = h.range(*h.span("can't", 0, si), 0.03, 0.06)
    hear = h.range(h.span('hear', 0, si)[0], h.span('you', 0, si)[1], 0.03, 0.12)
    shout = h.clip("CAN'T HEAR YOU", 0, pre=0.03, post=0.12)

    def stabs(beat):
        s.vocal(beat, cant, 0.85, 0, 0.1, 0.2)
        s.vocal(beat + 1, cant, 0.85, 0, 0.1, 0.2)
        s.vocal(beat + 2, hear, 0.85, 0, 0.2, 0.35)

    # intro: the room, and a conversation nobody can hear
    s.section('Intro', 0)
    for b in (0, 4, 8, 12):
        s.chord('music', b * 4, pad, s.bar * 4, 'saw', 7, 0.014, (900, 900), 1.0, 0.45, 0.2, 0.6, 0.8)
    s.pat('drums', ch, 'x.x.x.x.x.x.x.x.', 11, 4, 0.3, 0.2)
    s.pat('drums', sn, '........o.......', 7, 8, 0.35)
    s.vocal(2.0, you(0, 1), 0.95, -0.2, 0.35, processed=True)
    s.vocal(8.0, you(2, 4), 0.95, -0.2, 0.35, processed=True)
    s.vocal(13.0, h.clip('WHAT', 0, post=0.2), 1.0, 0.2, 0.35)
    s.vocal(16.0, you(5, 7), 1.0, -0.2, 0.35, processed=True)
    s.vocal(24.0, you(8, 9), 1.0, -0.2, 0.35, processed=True)
    s.vocal(32.0, h.clip("I CAN'T HEAR YOU", 0, post=0.3), 1.05, 0.2, 0.4, 0.3)
    s.add('fx', 44, gb.riser(s.bar * 4), 0.8)
    # the last bar drops to a hiss; she answers in a whisper
    s.mutes.append((('drums', 'music', 'fx'), 60, 64))
    s.add('amb', 60, gb.ff(gb.noise(int(s.bar * SR)), 'highpass=f=6000') * np.linspace(0.02, 0.1, int(s.bar * SR)), 1.0)
    s.vocal(60.5, h.clip('but I feel you', 1, post=0.4), 0.95, 0, 0.6, 0.3)
    s.add('fx', 64, gb.crash(), 0.6)
    s.add('fx', 64, gb.downlifter(1.2), 0.5)
    s.section('Drop', 16)
    drop(16, 32, [seq1, seq1, seq2, seq1])
    s.lead(64, sung)
    stabs(96)
    s.vocal(104.5, h.clip("I can't hear you... but I feel you", 0, post=0.35), 1.0, 0, 0.2, 0.3)
    s.vocal(120.0, you(14, 16), 1.0, -0.15, 0.3, 0.45, processed=True)
    s.lead(128, sung, third=3, key=4)
    stabs(160)
    s.vocal(168.5, h.clip("I can't hear you... but I feel you", 0, post=0.35), 1.0, 0, 0.2, 0.3)
    s.lead(176, sung)
    # breakdown: keys, no drums; the boy gives up, she doesn't
    s.section('Breakdown', 48)
    for i, c in enumerate(['Em9', 'Cmaj7', 'G', 'D'] * 2):
        s.keys('music', 192 + i * 8, KC[c], s.bar * 2, 0.7, 0.5, 0.8)
        s.chord('music', 192 + i * 8, KC[c], s.bar * 2, 'saw', 5, 0.012, (900, 900), 1.0, 0.25, 0.3, 0.4, 0.5)
    s.level(192, 240, -5.0)
    s.vocal(196.0, you(10, 13, pre=0.6), 1.0, -0.15, 0.35, processed=True)
    s.lead(208, sung, verb=0.55, dly=0.35)
    wa, wb = h.span("I can't hear you", 2)[0], h.span('but I feel you', 1)[1]
    s.vocal(224.0, h.range(wa, wb, 0.05, 0.4), 1.0, 0, 0.5, 0.35)
    s.section('Build', 60)
    s.build(60, 4, sn, gap=1.0, hp=800)
    s.vocal(248.0, you(17, 21), 1.0, 0, 0.3, 0.2, processed=True)
    s.section('Drop 2', 64)
    drop(64, 32, [seq2, seq1, seq2, seq1])
    s.vocal(256.0, h.clip("I CAN'T HEAR YOU", 0, post=0.3), 1.05, 0, 0.4, 0.4)
    s.lead(272, sung, third=3, key=4)
    stabs(304)
    s.vocal(312.5, h.clip("I can't hear you... but I feel you", 0, post=0.35), 1.0, 0, 0.2, 0.3)
    s.vocal(328.0, you(14, 16), 1.0, -0.15, 0.3, 0.45, processed=True)
    s.lead(336, sung, third=3, key=4)
    stabs(368)
    s.section('Outro', 96)
    s.pat('drums', ch, 'x.x.x.x.x.x.x.x.', 8, 96, 0.3, 0.2)
    s.pat('drums', sn, '........o.......', 8, 96, 0.35)
    for b in (96, 100, 104, 108):
        s.chord('music', b * 4, pad, s.bar * 4, 'saw', 7, 0.014, (900, 900), 1.0, 0.45, 0.2, 0.6, 0.8)
    s.vocal(400.0, shout, 0.85, 0, 0.7, 0.5)
    s.vocal(424.5, h.clip('but I feel you', 1, post=0.6), 0.9, 0, 0.7, 0.4)
    return s


# ------------------------------------------------------------------ 6 Don't Let It End: techno, 130, G minor, 96 bars
def dont_let_it_end():
    s = Full(130, 96)
    cr = Crowd()
    L = cr.lines
    k, cl, oh, ch, rm, sn = gb.kick('techno'), gb.clap(), gb.hat(True), gb.hat(), gb.rim(), gb.snare('house')
    PC = {'Gm9': [N('G3'), N('Bb3'), N('D4'), N('F4'), N('A4')], 'Ebmaj7': [N('Eb3'), N('G3'), N('Bb3'), N('D4')],
          'Cm9': [N('C3'), N('Eb3'), N('G3'), N('Bb3'), N('D4')], 'D7': [N('D3'), N('F#3'), N('A3'), N('C4')]}
    s.section('Intro', 0)
    s.pat('drums', k, 'x...x...x...x...', 48, 0, 1.0, mark='kick')
    s.pat('drums', k, 'x...x...x...x...', 28, 64, 1.0, mark='kick')
    s.pat('drums', oh, '..x...x...x...x.', 44, 4, 0.45, 0.1)
    s.pat('drums', oh, '..x...x...x...x.', 24, 64, 0.45, 0.1)
    s.pat('drums', ch, 'xoxxxoxxxoxxxoxx', 32, 16, 0.22, -0.2)
    s.pat('drums', ch, 'xoxxxoxxxoxxxoxx', 16, 64, 0.22, -0.2)
    s.pat('drums', cl, '....x.......x...', 40, 8, 0.6)
    s.pat('drums', cl, '....x.......x...', 20, 64, 0.6)
    s.pat('drums', rm, 'x..x..x..x..x...', 16, 32, 0.3, 0.4)
    s.pat('drums', rm, 'x..x..x..x..x...', 16, 64, 0.3, 0.4)
    kb = s.buses['drums'].mean(0)
    rum = gb.ff(gb.reverb(kb, 1.4, 0.0, 600)[0], 'lowpass=f=130,lowpass=f=130')
    s.buses['bass'] = np.stack([rum, rum])
    # acid: closed, then opening, out for the breakdown, wide open, then closing
    seq = [N('G1'), N('G2'), N('Bb1'), N('G1'), N('F2'), N('G1'), N('D2'), N('G1'),
           N('G1'), N('Bb2'), N('G1'), N('C2'), N('G1'), N('D2'), N('F2'), N('G2')]
    acc = 'x..x..x...x..x.x'
    step = s.beat / 4
    i0, i1 = int(s.time(64) * SR), int(s.time(352) * SR)
    n = i1 - i0
    steps = int(n / (step * SR))
    f, env, pulse = np.full(n, gb.hz(seq[0])), np.zeros(n), np.zeros(n)
    up, dn = int(0.002 * SR), int(0.004 * SR)
    for i in range(steps):
        a, b = int(i * step * SR), min(n, int((i + 1) * step * SR))
        f[a:] = gb.hz(seq[i % 16])
        hit = acc[i % 16] == 'x'
        gl = min(int(step * (1.8 if hit else 0.9) * SR), n - a)
        g = np.full(gl, 1.0 if hit else 0.7)
        g[:up] *= np.linspace(0, 1, up)
        g[-dn:] *= np.linspace(1, 0, dn)
        env[a:a + gl] = np.maximum(env[a:a + gl], g)
        P = min(int(step * 2 * SR), n - a)
        pe = (1.0 if hit else 0.45) * np.exp(-gb.t_(P) / 0.07)
        pe[:44] *= np.linspace(0, 1, 44)
        pulse[a:a + P] = np.maximum(pulse[a:a + P], pe)
    ph = (np.cumsum(np.repeat(f, 4)) / (SR * 4)) % 1.0
    src = gb.down4(2 * ph - 1)[:n] * env
    pts = [(64, 250), (128, 700), (192, 2600), (256, 2600), (320, 3200), (352, 400)]
    tt = (np.arange(n) / SR) / s.beat + 64
    base = np.exp(np.interp(tt, [p[0] for p in pts], [np.log(p[1]) for p in pts]))
    acid = gb.sat(gb.svf(src, base * (1 + 3.5 * pulse), 0.88), 2.2)
    acid[-int(0.25 * SR):] *= np.linspace(1, 0, int(0.25 * SR)) ** 2
    g = np.ones(n)
    b0, b1, f = int(s.time(192) * SR) - i0, int(s.time(256) * SR) - i0, int(s.beat * SR)
    g[b0 - f:b0] = np.linspace(1, 0, f) ** 2
    g[b0:b1] = 0
    acid *= g
    st = np.zeros((2, s.n))
    st[:, i0:i1] = gb.widen(acid, 5, 0.3)[:, :n]
    s.buses['music'] = st
    # the strangers: one every two bars, then pairs, then everyone
    s.section('Voices', 8)
    pans = [-0.5, 0.5, -0.3, 0.3, -0.6, 0.6, 0]
    for i in range(7):
        s.vocal(32 + i * 8, L[i], 1.0, pans[i], 0.2, 0.3)
    s.section('Acid', 16)
    for j, b in enumerate(range(88, 128, 4)):
        s.vocal(b, L[j % 7], 0.9, pans[j % 7], 0.2, 0.25)
    dont = cr.word("DON'T", post=0.04)

    def everyone(bar):
        for i in range(7):
            s.vocal(bar * 4 + (i % 2) * 0.5, L[i], 0.55, [-0.7, 0.7, -0.4, 0.4, -0.85, 0.85, 0][i], 0.25, 0.1)

    def stutter(beat):
        for b_ in (0, 0.5, 1.0, 1.5):
            s.vocal(beat + b_, (dont, 0.0), 0.8, 0, 0.1, 0.2)
        s.vocal(beat + 2, L[2], 0.9, 0, 0.25, 0.35)

    s.section('Peak', 32)
    s.add('fx', 120, gb.riser(s.bar * 2), 0.6)
    s.add('fx', 128, gb.crash(), 0.5)
    for bar in (32, 36, 40, 44):
        everyone(bar)
    stutter(152)
    stutter(184)
    s.fill(47, sn)
    # breakdown: no kick, chords, the quiet ones
    s.section('Breakdown', 48)
    for i, c in enumerate(['Gm9', 'Ebmaj7', 'Cm9', 'D7'] * 2):
        s.chord('music', 192 + i * 8, PC[c], s.bar * 2, 'saw', 7, 0.014, (1300, 800), 1.0, 0.5, 0.6, 0.3, 0.6)
    for bar, i in ((49, 1), (52, 4), (55, 3), (58, 6)):
        s.vocal(bar * 4, L[i], 1.0, 0, 0.6, 0.4)
    s.build(60, 4, sn, hp=800)
    s.vocal(252.5, L[2], 1.0, 0, 0.3, 0.2)
    s.section('Peak 2', 64)
    for bar in (64, 68, 72, 76):
        everyone(bar)
    stutter(280)
    stutter(312)
    s.fill(79, sn)
    s.section('Outro', 80)
    for i, c in enumerate(['Gm9', 'Ebmaj7']):
        s.chord('music', 352 + i * 16, PC[c], s.bar * 4, 'saw', 7, 0.014, (1100, 800), 1.0, 0.45, 0.7, 0.3, 1.0)
    s.vocal(352.5, L[6], 0.9, 0, 0.6, 0.4)
    s.vocal(364.0, L[7], 1.0, 0, 0.7, 0.4)
    return s


# ------------------------------------------------------------------ 7 Say It Back: voice note into 2-step, 140, Db major, 88 bars
def say_it_back():
    s = Full(140, 88, swing=0.12)
    h = Her('07_say_it_back')
    h.x = declick(h.x)
    C = {'Dbmaj9': [N('Db3'), N('F3'), N('Ab3'), N('C4'), N('Eb4')], 'Bbm9': [N('Bb2'), N('Db3'), N('F3'), N('Ab3'), N('C4')],
         'Gbmaj9': [N('Gb2'), N('Bb2'), N('Db3'), N('F3'), N('Ab3')], 'Ab': [N('Ab2'), N('C3'), N('Eb3'), N('Ab3'), N('Bb3')]}
    R = {'Dbmaj9': N('Db2'), 'Bbm9': N('Bb1'), 'Gbmaj9': N('Gb1'), 'Ab': N('Ab1')}
    prog = ['Dbmaj9', 'Bbm9', 'Gbmaj9', 'Ab']
    sfx = vt.read(V + 'sfx_dawn.mp3')
    amb = np.tile(sfx, 13)[:int(s.time(352) * SR)]
    amb[:int(1.0 * SR)] *= np.linspace(0, 1, int(1.0 * SR))
    amb[-int(4 * SR):] *= np.linspace(1, 0, int(4 * SR))
    s.add('amb', 0, gb.widen(amb, 11, 0.7), 1.0)
    k, sn, ch, oh, rm = gb.kick('soft'), gb.snare('house'), gb.hat(), gb.hat(True), gb.rim()
    two = [(k, 'x.........x.....', 1.0, 0, 'kick'), (sn, '....x.......x...', 0.75, 0, 'duck'), (ch, '.xox.xoxx.ox.xox', 0.3, 0.25, None),
           (rm, '...x......x.....', 0.3, -0.3, None), (oh, '..............x.', 0.25, 0, None)]
    ghost = [(k, '.......x........', 0.6, 0, 'kick')]

    def keys(bar0, bars, gain=0.55):
        for bar in range(bar0, bar0 + bars):
            s.keys('music', bar * 4, C[prog[bar % 4]], s.bar * 1.02, gain, 0.45, 0.7)

    def bass(bar0, bars):
        for bar in range(bar0, bar0 + bars):
            for st, l in [(0, 5), (6, 3), (10, 5)]:
                s.bass(bar * 4 + st / 4, R[prog[bar % 4]], l * s.beat / 4, 'sine', (600, 300), 0.1, 0.1, 1.6, 0.9)

    def pads(bar0, bars):
        for bar in range(bar0, bar0 + bars):
            s.chord('music', bar * 4, C[prog[bar % 4]], s.bar, 'saw', 5, 0.012, (1600, 900), 0.6, 0.25, 0.4, 0.25, 0.15)

    a = h.span("Hey... it's me", 0)[0]
    b = h.span("You don't have to say it back", 0)[1]
    note = phone(h.range(a, b, 0.25, 0.4))
    love = phone(h.clip('I think... I love you', 0, post=0.3))
    end = phone(h.range(h.span('I think', 0)[0], b, 0.4, 0.5))
    tail = phone(h.clip("You don't have to say it back", 0, post=0.5))
    whisper = h.clip('Say it back... say it back', 0, post=0.5)
    pa = h.idx("You don't have to say it back")
    sy, it, bk = h.span('say', 0, pa), h.span('it', 0, pa + 18), h.span('back', 0, pa)
    li = h.idx('I love you')
    lv, yu = h.span('love', 0, li), h.span('you', 0, li)
    cx = {'say': vox.cut(h.x, sy[0] - 0.02, sy[1] + 0.02, 0.003, 0.01), 'it': vox.cut(h.x, it[0] - 0.01, it[1] + 0.02, 0.003, 0.01),
          'back': vox.cut(h.x, bk[0] - 0.01, bk[1] + 0.12, 0.003, 0.04),
          'I': vox.cut(h.x, h.st[li] - 0.02, h.en[li] + 0.03, 0.003, 0.01),
          'love': vox.cut(h.x, lv[0] - 0.01, lv[1] + 0.03, 0.003, 0.01), 'you': vox.cut(h.x, yu[0] - 0.01, yu[1] + 0.15, 0.003, 0.05)}
    sib = lambda n: [(0, 'say', N(n[0]), 2), (2, 'it', N(n[1]), 2), (4, 'back', N(n[2]), 6)]
    ily = lambda n, L=(3, 3, 8): [(0, 'I', N(n[0]), L[0]), (3, 'love', N(n[1]), L[1]), (6, 'you', N(n[2]), L[2])]

    def phrase(bar0, extra=False):   # 8 bars of chops, with the voice note answering
        for i, notes in enumerate([('F4', 'Eb4', 'Db4'), ('F4', 'Eb4', 'Bb3'), ('Ab4', 'F4', 'Eb4'), ('Ab4', 'F4', 'C4')]):
            s.chops((bar0 + i) * 4, sib(notes), cx, gain=1.0 if i % 2 == 0 else 0.9, verb=0.5, dly=0.25)
            if extra:
                s.chops((bar0 + i) * 4, sib(tuple(x[:-1] + str(int(x[-1]) + 1) for x in notes)), cx, gain=0.35, verb=0.5, pan=0.4)
        s.vocal((bar0 + 4) * 4 - 0.5, love, 0.85, 0, 0.3, 0.3, processed=True)
        s.chops((bar0 + 6) * 4, ily(('Ab4', 'F4', 'Eb4')), cx, gain=0.9, verb=0.5, dly=0.3)
        s.chops((bar0 + 7) * 4, ily(('F4', 'Eb4', 'Db4')), cx, gain=0.9, verb=0.5, dly=0.3)

    s.section('Voice note', 0)
    keys(1, 15)
    s.vocal(0.5, note, 0.8, 0, 0.12, processed=True)
    s.section('Rooftop', 8)
    s.kit(8, 6, [(ch, '.xox.xoxx.ox.xox', 0.25, 0.25, None), (rm, '...x......x.....', 0.3, -0.3, None)])
    bass(12, 4)
    s.vocal(36.0, whisper, 1.0, 0, 0.5, 0.3)
    s.chops(48, ily(('F4', 'Eb4', 'Db4')), cx, gain=0.9, verb=0.6, dly=0.35, stretch=1.5)
    s.build(14, 2, sn, hp=500)
    s.section('Drop', 16)
    s.kit(16, 16, two)
    s.kit(17, 15, ghost)
    keys(16, 16, 0.8)
    bass(16, 16)
    phrase(16)
    phrase(24)
    s.section('Break', 32)
    keys(32, 8, 0.6)
    pads(32, 8)
    s.level(128, 160, -3.0)
    s.vocal(132.5, tail, 0.9, 0, 0.4, 0.4, processed=True)
    s.chops(144, ily(('F4', 'Eb4', 'Db4')), cx, gain=0.95, verb=0.7, dly=0.4, stretch=2)
    s.chops(152, ily(('Ab4', 'F4', 'Eb4')), cx, gain=0.95, verb=0.7, dly=0.4, stretch=2)
    s.section('Build', 40)
    keys(40, 8, 0.7)
    s.kit(40, 6, [(ch, '.xox.xoxx.ox.xox', 0.25, 0.25, None), (k, 'x.......x.......', 0.7, 0, 'kick')])
    bass(44, 4)
    s.vocal(164.0, whisper, 1.0, 0, 0.5, 0.3)
    s.vocal(176.0, whisper, 0.9, 0, 0.6, 0.4)
    s.build(46, 2, sn, hp=500)
    s.section('Drop 2', 48)
    s.kit(48, 24, two)
    s.kit(49, 23, ghost)
    keys(48, 24, 0.8)
    pads(48, 24)
    bass(48, 24)
    phrase(48, extra=True)
    phrase(56, extra=True)
    phrase(64, extra=True)
    s.section('Outro', 72)
    keys(72, 16, 0.6)
    s.kit(72, 4, two)
    bass(72, 4)
    s.chops(288, sib(('F4', 'Eb4', 'Db4')), cx, gain=0.9, verb=0.6, dly=0.4)
    s.vocal(311.5, end, 0.95, 0, 0.3, 0.3, processed=True)
    return s


TRACKS = {1: ('01-out-of-office', out_of_office, {}),
          2: ('02-golden-hour', golden_hour, dict(levels=dict(music=-21.0))),
          3: ('03-plus-one', plus_one, dict(levels=dict(amb=-22.0))),
          4: ('04-cant-hear-you', cant_hear_you, dict(levels=dict(bass=-16.0, drums=-15.0, amb=-30.0))),
          6: ('06-dont-let-it-end', dont_let_it_end, dict(levels=dict(bass=-20.0, music=-19.0), pump=0.4)),
          7: ('07-say-it-back', say_it_back, dict(levels=dict(amb=-24.0, music=-20.0, vox=-14.0), verb_rel=-9))}

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for i in [int(a) for a in sys.argv[1:]] or list(TRACKS):
        name, fn, mix = TRACKS[i]
        t = time.time()
        gb.RNG = np.random.default_rng(7)
        print(f'{name} ...', flush=True)
        s = fn()
        y = s.finish(**mix)
        gb.write(OUT + name + '.wav', y)
        json.dump({'bpm': s.bpm, 'bar': s.bar, 'sections': [(n, b, round(b * s.bar, 2)) for n, b in s.secs]},
                  open(OUT + name + '.json', 'w'))
        secs = '  '.join(f'{n} {int(b * s.bar // 60)}:{int(b * s.bar % 60):02d}' for n, b in s.secs)
        print(f'   {len(y[0]) / SR / 60:.2f} min, peak {np.abs(y).max():.3f}, {time.time() - t:.0f} s\n   {secs}', flush=True)

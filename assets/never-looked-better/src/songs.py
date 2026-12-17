"""Full songs for Never Looked Better, built from the saved one-take vocals.

python3 -I songs.py [track numbers...]   (1 2 3 4 6 7)
Writes each song's master and premaster WAVs and its sections to $NLB_SONGS (default: a temp folder); with
$NLB_STEMS set to a folder, also each song's processed buses. Arranges with the groovebox and vocal chain from
demos.py, then mixes and masters with lib/studio.py using the song's settings in TRACKS.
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
import studio  # noqa: E402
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

    def vocal(self, beat, clip, gain=1.0, pan=0.0, verb=0.0, dly=0.0, bus='vox', processed=False):
        """As demos.Song.vocal, plus a 4 ms fade at the very end: the chain's filters can leave the last sample off zero"""
        y, lead = clip if isinstance(clip, tuple) else (clip, 0.0)
        y = np.array(y if processed else vox.chain(y), float)
        r = min(int(0.004 * SR), y.shape[-1] // 4)
        y[..., -r:] *= np.linspace(1, 0, r)
        super().vocal(beat, (y, lead), gain, pan, verb, dly, bus, processed=True)

    VEL = {'x': 1.0, 'X': 1.2, 'o': 0.5, 'g': 0.3, **{str(d): d / 10 for d in range(1, 10)}}
    jit = 0.0          # dB of random level variation on every non-kick drum hit (a drummer never hits twice the same)

    def pat(self, bus, sound, steps, bars, start=0, gain=1.0, pan=0.0, mark=None):
        """16 steps per bar: x = 1, X = 1.2, o = 0.5, g = ghost 0.3, digits 1-9 = 0.1-0.9, . = rest"""
        for bar in range(start, start + bars):
            for k, c in enumerate(steps):
                if c not in self.VEL:
                    continue
                beat = bar * 4 + k * 4 / len(steps)
                g = gain * self.VEL[c]
                if self.jit and mark != 'kick':
                    g *= 10 ** (gb.RNG.normal(0, self.jit) / 20)
                self.add(bus, beat, sound, g, pan)
                if mark == 'kick':
                    self.kicks.append(self.time(beat))
                elif mark == 'duck':
                    self.ducks.append(self.time(beat))

    def kit(self, bar0, bars, parts):
        """parts: (sound, steps, gain, pan, mark[, bus]); kick marks go to the kick bus"""
        for p_ in parts:
            snd, steps, gain, pan, mark = p_[:5]
            bus = p_[5] if len(p_) > 5 else ('kick' if mark == 'kick' else 'drums')
            self.pat(bus, snd, steps, bars, bar0, gain, pan, mark)

    def rev_crash(self, beat, beats=2.0, gain=0.5):
        """A reversed crash swelling into a downbeat"""
        y = self._memo(('revc', beats), lambda: studio.edge(gb.norm(studio.crash(beats * self.beat * 1.2)[::-1][-int(beats * self.beat * SR):], 0.6), 0.02, 0.002))
        self.add('fx', beat - beats, y, gain)

    def fill(self, bar, snd, gain=0.55, steps=(10, 12, 13, 14, 15)):
        for k, st in enumerate(steps):
            self.add('drums', bar * 4 + st / 4, snd, gain * (0.6 + 0.1 * k))

    def build(self, bar0, bars, snd, gap=0.5, hp=900, rise=True, crash=True, buses=('drums', 'tops', 'sub', 'bass', 'music', 'fx')):
        """Snare roll that speeds up, a riser, a high-pass sweep on the music, then silence before the drop"""
        b0, b1 = bar0 * 4, (bar0 + bars) * 4
        beat = b0
        while beat < b1 - gap - 1e-9:
            left = b1 - beat
            step = 1.0 if left > 8 else 0.5 if left > 4 else 0.25 if left > 1.5 else 0.125
            self.add('drums', beat, snd, 0.22 + 0.6 * (beat - b0) / (b1 - b0))
            beat += step
        if rise:
            self.add('fx', b0, studio.white_riser((b1 - b0) * self.beat), 0.8)
        if hp:
            self.sweeps.append(('music', b0, b1 - gap, 30, hp, 'hp'))
        if gap:
            self.mutes.append((buses, b1 - gap, b1))
        if crash:
            self.add('fx', b1, self._memo('crash', studio.crash), 0.6)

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

    def level(self, b0, b1, db, buses=('music', 'mrev', 'drums', 'tops', 'sub', 'bass')):
        """Turn some buses down for a stretch, e.g. a breakdown, so the drop that follows lands"""
        self.levels.append((b0, b1, db, buses))

    def finish(self, studio_cfg=None, **mix):
        # the kick has its own bus now; anything aimed at the drums applies to it too
        with_kick = lambda bs: tuple(bs) + tuple(x for x in ('kick', 'tops') if 'drums' in bs and x not in bs)
        self.sweeps = self.sweeps + [(x,) + w[1:] for w in self.sweeps if w[0] == 'drums' for x in ('kick', 'tops')]
        self.mutes = [(with_kick(bs), b0, b1) for bs, b0, b1 in self.mutes]
        self.levels = [(b0, b1, d, with_kick(bs)) for b0, b1, d, bs in self.levels]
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
        if os.environ.get('NLB_STEMS') and studio_cfg is None:
            os.makedirs(os.environ['NLB_STEMS'], exist_ok=True)
            for b, x in self.buses.items():
                gb.write(os.path.join(os.environ['NLB_STEMS'], b + '.wav'), x)
        if studio_cfg is not None:
            y, self.premaster = studio.mixdown(self, studio_cfg, os.environ.get('NLB_STEMS'))
            return y
        return mixdown(self, **mix)


def tuned(h, a, b, key, scale, amount=1.0, pre=0.05, post=0.35):
    y, ld = h.range(a, b, pre, post)
    return vox.autotune(y, key, scale, amount), ld


def phone(c):
    return vox.phone(c[0]), c[1]


# ------------------------------------------------------------------ studio kit helpers
def layer(*parts):
    """Mix sounds into one: parts = (sound, gain, delay in seconds)"""
    L = max(len(x) + int(d * SR) for x, g, d in parts)
    y = np.zeros(L)
    for x, g, d in parts:
        i = int(d * SR)
        y[i:i + len(x)] += g * x
    return gb.norm(y, 0.92)


def timed(s, notes):
    """(beat, midi, beats) -> (seconds, midi, seconds), through the song's swing, so lines line up with the drums"""
    return [(s.time(b), m, s.time(b + d) - s.time(b)) for b, m, d in notes]


# ------------------------------------------------------------------ 1 Out of Office: tech house, 126, A minor, 92 bars
def out_of_office():
    s = Full(126, 92, swing=0.08)           # 54%: only the off 16ths move; kick and clap stay on the grid
    s.jit = 0.8
    h = Her('01_out_of_office')
    r = words('receptionist')
    k = studio.kick(55.0, 210, 0.04, 0.22, hold=0.025, click=0.3, knock=0.35, drive=1.7)        # A1, the key's root
    cl = layer((studio.clap(4, 0.01, 0.11, 1000, 0.8, body=0.35, body_f=160), 1.0, 0.0),        # a second, brighter
               (studio.clap(3, 0.009, 0.08, 1350, 0.9), 0.45, 0.011))                            # clap 11 ms late
    ch, oh, rd = studio.hat(0.045), studio.hat(0.16, True), studio.ride(0.3)
    sh, rm, sn = studio.shaker(0.035), studio.rim(), studio.snare(190, 0.05, 0.12, 1300)
    cg_hi, cg_lo = studio.conga(330, 0.1), studio.conga(220, 0.14)
    hats = '6594659465946594'               # accents on the off 8ths, every 4th 16th quieter
    groove = [(k, 'x...x...x...x...', 1.0, 0, 'kick'), (sh, '3434343434343434', 0.5, 0.25, None, 'tops')]
    full = groove + [(cl, '....x.......x...', 0.85, 0, None), (oh, '..x...x...x...x.', 0.4, -0.15, None, 'tops'),
                     (ch, hats, 0.32, 0.2, None, 'tops'), (rm, '...6..5....7..5.', 0.5, -0.35, None),
                     (sn, '..............3.', 0.6, 0.1, None)]
    perc = [(cg_hi, '..7..5....8..6..', 0.35, 0.4, None), (cg_lo, '.......6......5.', 0.4, -0.4, None)]
    ride = [(rd, '..x...x...x...x.', 0.3, -0.3, None, 'tops')]
    C = {'Am9': [N('A3'), N('C4'), N('E4'), N('G4'), N('B4')], 'Fmaj9': [N('F3'), N('A3'), N('C4'), N('E4'), N('G4')],
         'Dm9': [N('D3'), N('F3'), N('A3'), N('C4'), N('E4')], 'Em7': [N('E3'), N('G3'), N('B3'), N('D4'), N('G4')]}
    root = {'Am9': N('A1'), 'Fmaj9': N('F1')}

    def stabs(bar0, bars, gain=0.6):
        for bar in range(bar0, bar0 + bars):
            for step in (3, 10):
                s.chord('music', bar * 4 + step / 4, C['Am9' if bar % 2 == 0 else 'Fmaj9'], 0.22, 'saw', 3, 0.01, (3200, 500), 0.07, gain, 0.35, 0.3)

    def bassline(bar0, bars, rolling=False):
        """sub (sine) + mid (filtered saw, velocity opens the filter); offbeat, or rolling 16ths that skip each beat's first"""
        L = s.beat / 4 * (0.85 if rolling else 1.6)
        for bar in range(bar0, bar0 + bars):
            rt = root['Am9' if bar % 2 == 0 else 'Fmaj9']
            if rolling:
                hits = [(b4 * 4 + off, rt + (12 if off == 2 else 0), v) for b4 in range(4) for off, v in ((1, 0.75), (2, 1.0), (3, 0.6))]
                if bar % 2 == 1:
                    hits[-1] = (15, N('G1'), 0.9)
            else:
                hits = [(2, rt, 1.0), (6, rt, 0.85), (7, rt + 12, 0.7), (10, rt, 1.0), (14, rt if bar % 2 == 0 else N('G1'), 0.9)]
            for st_, m, v in hits:
                b = bar * 4 + st_ / 4
                s.add('bass', b, s._memo(('mb', m, v, rolling), lambda m=m, v=v: studio.mid_bass(m, L, v)), 1.0)
                s.add('sub', b, s._memo(('sb', m, rolling), lambda m=m: studio.sub(m, L, release=0.02, drive=1.3)), 0.9)

    # intro: the auto-reply on the phone, the club behind a closed door that opens over 16 bars
    s.section('Intro', 0)
    s.kit(0, 8, groove + [(rm, '...x.......x..x.', 0.35, -0.3, None), (oh, '..............x.', 0.35, -0.15, None, 'tops')])
    s.kit(8, 8, full)
    for bar in (0, 2, 4, 6):
        s.chord('music', bar * 4, C['Am9'], s.bar * 2, 'saw', 5, 0.012, (1100, 700), 1.0, 0.4, 0.5, 0.3, 0.6)
    stabs(8, 8, 0.45)
    s.sweeps += [('drums', 0, 64, 300, 18000, 'lp'), ('music', 32, 64, 500, 18000, 'lp')]
    s.vocal(0.5, phone(r.clip(0, 4)), 0.9, 0, 0.15, processed=True)
    s.vocal(8.25, phone(r.clip(5, 11)), 0.9, 0, 0.15, processed=True)
    s.vocal(16.25, phone(r.clip(12, 15)), 0.9, 0, 0.15, processed=True)
    s.vocal(24.5, phone(r.clip(16, 16)), 0.9, 0, 0.4, 0.3, processed=True)
    s.add('fx', 56, studio.white_riser(s.bar * 2), 0.8)
    s.rev_crash(64)
    s.vocal(62.5, h.clip('Out of office', 2), 0.8, 0, 0.6)
    s.add('fx', 64, s._memo('crash', studio.crash), 0.6)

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

    # drop 1: offbeat bass; congas join halfway
    s.section('Drop', 16)
    s.kit(16, 16, full)
    s.kit(24, 8, perc)
    stabs(16, 16)
    bassline(16, 16)
    hook_block(64)
    s.chops(96, riff2, ch_, gain=0.8, verb=0.2, dly=0.25)
    s.vocal(104.5, h.clip('Out of office... out of my mind', 0, post=0.3), 0.95, 0, 0.2, 0.3)
    s.vocal(125.0, h.clip('Out of office', 2, post=0.4), 0.8, 0, 0.7, 0.4)
    s.fill(31, sn)
    # groove: the receptionist stuck on repeat, the riff answering her; the bass starts rolling
    s.section('Groove', 32)
    s.add('fx', 128, s._memo('crash', studio.crash), 0.45)
    s.kit(32, 16, full + perc + ride)
    stabs(40, 8)
    bassline(32, 16, rolling=True)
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
    s.pat('tops', sh, '3434343434343434', 8, 48, 0.5, 0.25)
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
    # drop 2: everything, rolling bass, the ride and a ghost kick before beat 4
    s.section('Drop 2', 60)
    s.rev_crash(240)
    s.kit(60, 16, full + perc + ride + [(k, '..........3.....', 1.0, 0, None, 'kick')])
    stabs(60, 16, 0.7)
    s.add('fx', 272, s._memo('crash', studio.crash), 0.5)
    bassline(60, 16, rolling=True)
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
    s = Full(105, 76, swing=0.1)            # 55%
    s.jit = 0.9
    h = Her('02_golden_hour')
    prog = ['Bm', 'G', 'D', 'A']
    C = {'Bm': [N('B3'), N('D4'), N('F#4')], 'G': [N('G3'), N('B3'), N('D4')], 'D': [N('D4'), N('F#4'), N('A4')],
         'A': [N('A3'), N('C#4'), N('E4')]}
    R = {'Bm': N('B1'), 'G': N('G1'), 'D': N('D2'), 'A': N('A1')}
    k = studio.kick(61.7, 190, 0.035, 0.16, hold=0.02, click=0.12, knock=0.3, drive=1.5)       # B1: deep, round, short
    sn = studio.snare(240, 0.035, 0.07, 1000, 7000, crack=0.35, mix=0.65)                       # short, no tail, 1-3 kHz
    cl = studio.clap(4, 0.011, 0.07, 1500, 0.9)
    ch, sh, rm = studio.hat(0.035), studio.shaker(0.03), studio.rim(1800)
    cg, cgl = studio.conga(290, 0.1), studio.conga(200, 0.14)
    dembow = [(k, 'x...x...x...x...', 1.0, 0, 'kick'), (sn, '...x..x....x..x.', 0.75, 0, None),
              (cl, '...x............', 0.5, 0, None),                                       # a clap on the first snare
              (ch, '..x...x...x...x.', 0.35, 0.25, None, 'tops'), (sh, '3636363636363636', 0.45, -0.3, None, 'tops'),
              (cg, '.6....5..7....5.', 0.3, 0.35, None), (cgl, '....6.......5...', 0.3, -0.35, None)]

    def groove(bar0, bars, parts=dembow):
        s.kit(bar0, bars, parts)
        for bar in range(bar0, bar0 + bars):
            for st_ in (1, 5, 9, 13):                   # loose ghost snares, different every bar
                if gb.RNG.random() < 0.3:
                    s.add('drums', bar * 4 + st_ / 4, sn, 0.75 * 0.22)
            if bar % 4 == 3:                            # every 4th bar: a 16th snare fill and busier hats
                s.pat('drums', sn, '............4567', 1, bar, 0.75)
                s.pat('tops', ch, '4343434343434343', 1, bar, 0.3, 0.25)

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
            if bass == 'drop':      # sine sub, short notes: root, octave, fifth
                for st_, m, l in [(0, R[c], 2), (3, R[c], 2), (6, R[c] + 12, 1.5), (8, R[c], 2), (11, R[c] + 7, 2), (14, R[c] + 12, 1.5)]:
                    s.add('sub', bar * 4 + st_ / 4, s._memo(('gsub', m, l), lambda m=m, l=l: studio.sub(m, l * s.beat / 4, drive=1.6)), 1.0)
            elif bass == 'long':
                s.add('sub', bar * 4, s._memo(('glong', R[c]), lambda m=R[c]: studio.sub(m, s.bar * 0.9, attack=0.02, release=0.2, drive=1.3)), 0.8)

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
    synth = []

    def lead_bars(bar0, pats):
        for i, p in enumerate(pats):
            s.chops((bar0 + i) * 4, p, cx, formant='shifted', gain=0.95, verb=0.15, dly=0.15 + 0.05 * (i % 2))
            synth.extend(((bar0 + i) * 4 + st_ / 4, m - 12, ln / 4) for st_, _, m, ln in p)   # a gliding synth an octave under

    sung = tuned(h, *h.span('Meet me at golden hour', 1), 11, 'minor', post=0.4)
    french = h.clip("À l'heure dorée", 0, post=0.4)
    s.section('Intro', 0)
    music(0, 8, pad=True)
    s.pat('tops', sh, '3636363636363636', 4, 4, 0.4, -0.3)
    s.vocal(4.0, french, 0.75, 0, 0.6, 0.4)
    s.vocal(18.5, h.clip('Meet me at golden hour', 0, post=0.3), 1.0, 0, 0.3, 0.3)
    s.add('fx', 28, studio.white_riser(s.bar), 0.6)
    s.section('Verse', 8)
    groove(8, 8)
    music(8, 8, arp=True, pad=False, bass='long')
    s.vocal(40.5, h.clip('Meet me... at golden hour', 0, post=0.3), 1.0, 0, 0.25, 0.35)
    s.vocal(56.0, french, 0.7, 0, 0.5, 0.5)
    s.section('Pre-drop', 16)
    groove(16, 6)
    music(16, 8, arp=True, pad=True, bass='long')
    s.lead(64.5, sung, verb=0.3, dly=0.2)
    s.lead(80.5, sung, verb=0.3, dly=0.2, third=-3, key=11)
    s.build(22, 2, sn, gap=1.0, hp=600)
    s.rev_crash(96)
    s.section('Drop', 24)
    groove(24, 16)
    music(24, 16, arp=False, pad=True, bass='drop')
    lead_bars(24, [A, B, A, B, A, B, A2, B2, A, B, A, B, A2, B2])
    s.lead(152.5, sung, verb=0.3, dly=0.3)
    s.add('fx', 128, s._memo('crash', studio.crash), 0.45)
    s.section('Break', 40)
    music(40, 8, arp=True, pad=True)
    s.pat('tops', sh, '3636363636363636', 8, 40, 0.4, -0.3)
    s.vocal(160.0, french, 0.75, 0, 0.7, 0.6)
    s.vocal(176.5, h.clip('Meet me... at golden hour', 0, post=0.3), 1.0, 0, 0.35, 0.35)
    s.section('Build', 48)
    s.kit(48, 6, [(k, 'x...x...x...x...', 0.8, 0, 'kick'), (sh, '3636363636363636', 0.45, -0.3, None, 'tops')])
    music(48, 8, arp=True, pad=True, bass='long')
    s.lead(192.5, sung, verb=0.35, dly=0.25)
    s.lead(208.5, sung, verb=0.35, dly=0.25, third=-3, key=11)
    s.build(54, 2, sn, gap=1.0, hp=600)
    s.rev_crash(224)
    s.section('Drop 2', 56)
    groove(56, 16)
    music(56, 16, arp=False, pad=True, bass='drop')
    lead_bars(56, [A, B, A, B, A2, B2, A2, B2])
    s.lead(256.5, sung, verb=0.3, dly=0.3, third=-3, key=11)
    lead_bars(66, [A, B, A2, B2, A, B])
    s.add('fx', 256, s._memo('crash', studio.crash), 0.45)
    s.section('Outro', 72)
    music(72, 4, arp=True, pad=True)
    s.vocal(292.0, french, 0.8, 0, 0.8, 0.6)
    # the synth lead: legato, gliding where notes touch, under the chops (they stay the lead)
    seen, uniq = set(), []
    for n_ in synth:
        if n_[0] not in seen:
            seen.add(n_[0])
            uniq.append(n_)
    s.add('lead', 0, studio.glide_line(timed(s, uniq), 1.0, s.n, glide=0.045, cutoff=4200, drive=2.6), 1.0)
    return s


# ------------------------------------------------------------------ 3 Plus One: UK garage / bassline, 132, F# minor, 88 bars
def plus_one():
    s = Full(132, 88, swing=0.16)           # 58%: ghosts and hats swing, kick and clap on the grid
    s.jit = 0.9
    h = Her('03_plus_one')
    d = words('door')
    C = {'F#m7': [N('F#3'), N('A3'), N('C#4'), N('E4')], 'Dmaj7': [N('D3'), N('F#3'), N('A3'), N('C#4')],
         'E': [N('E3'), N('G#3'), N('B3'), N('E4')], 'C#m7': [N('C#3'), N('E3'), N('G#3'), N('B3')]}
    R = {'F#m7': N('F#1'), 'Dmaj7': N('D2'), 'E': N('E1'), 'C#m7': N('C#2')}
    prog = ['F#m7', 'Dmaj7', 'E', 'C#m7']
    k = studio.kick(46.2, 170, 0.03, 0.1, hold=0.03, length=0.24, click=0.2, knock=0.45, drive=1.6)   # F#1, soft, half a beat
    cl = studio.clap(4, 0.011, 0.1, 1200, 0.8, body=0.25, body_f=190)
    sn = studio.snare(215, 0.04, 0.09, 1500, 9000, crack=0.4)          # short, pitched up
    gh = studio.snare(180, 0.03, 0.06, 900, 5000, crack=0.1)            # the ghost: darker
    ch, oh, sh, rm, rd = studio.hat(0.03), studio.hat(0.12, True), studio.shaker(0.025), studio.rim(1600), studio.ride(0.3)
    tops = [(oh, '..9...9...9...9.', 0.4, -0.2, None, 'tops'), (ch, '...4...4...4...4', 0.35, 0.25, None, 'tops'),
            (sh, '.5.5.5.5.5.5.5.5', 0.4, 0.35, None, 'tops')]
    two = [(cl, '....x.......x...', 0.85, 0, 'duck'), (gh, '.......g.g....gg', 0.9, 0, None), (rm, '.6.......6...7..', 0.4, -0.35, None)] + tops

    def two_step(bar0, bars, kick=True):
        s.kit(bar0, bars, two)
        if kick:
            for bar in range(bar0, bar0 + bars):
                s.pat('kick', k, 'x.........x.....' if bar % 2 == 0 else 'x.......o.x.....', 1, bar, 1.0, mark='kick')

    def four(bar0, bars):           # the bassline switch: four to the floor, closed hat and ride on the offbeats
        s.kit(bar0, bars, [(k, 'x...x...x...x...', 1.0, 0, 'kick'), (cl, '....x.......x...', 0.85, 0, 'duck'),
                           (gh, '.......g.g....gg', 0.9, 0, None), (ch, '..6...6...6...6.', 0.45, 0.25, None, 'tops'),
                           (rd, '..6...6...6...6.', 0.35, -0.3, None, 'tops'), (sh, '.5.5.5.5.5.5.5.5', 0.4, 0.35, None, 'tops')])

    def outside(bar0, bars):
        s.pat('inside', k, 'x...x...x...x...', bars, bar0, 1.0)
        for bar in range(bar0, bar0 + bars):
            s.bass(bar * 4, R[prog[bar % 4]] + 12, s.bar * 0.9, 'square', (600, 300), 0.2, 0.2, 1.5, 0.5, bus='inside')

    RH = [(2, 0, 3), (5, 0, 1), (6, 12, 2), (8, 0, 3), (11, 7, 2), (13, 12, 2), (15, 10, 1)]   # beat 1 left to the kick
    subs = []

    def bassline(bar0, bars, up=0):
        for bar in range(bar0, bar0 + bars):
            r0 = R[prog[bar % 4]] + up
            prev = None
            for st_, iv, ln in RH:
                b = bar * 4 + st_ / 4
                subs.append((b, r0 + (iv if iv in (0, 12) else 0), ln / 4))
                m = r0 + 12 + iv
                dur = s.time(b + ln / 4) - s.time(b)
                g = s._memo(('org', m, round(dur, 4), prev), lambda m=m, dur=dur, ln=ln, prev=prev: studio.organ_bass(
                    m, dur, cutoff=1500, drive=2.2, wobble=0.7 if ln >= 2 else 0.0, wob_hz=1 / (3 * s.beat / 4), glide_from=prev))
                s.add('bass', b, g, 1.0)
                prev = m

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

    def drop(bar0, bars, style='two'):
        for b in range(bar0, bar0 + bars, 8):
            (four if style == 'four' or (style == 'mixed' and b - bar0 >= 8) else two_step)(b, 8)
        bassline(bar0, bars)
        stabs(bar0, bars)
        for b in range(bar0, bar0 + bars, 8):
            B = b * 4
            j = ((b - bar0) // 8) % 2
            chant(B, chant_a if j == 0 else chant_b)
            s.chops(B + 16, riff, cx, gain=0.95, verb=0.12, dly=0.2)
            s.vocal(B + 24.5, yrmpo(j), 1.0, 0, 0.2, 0.35)
            s.fill(b + 7, gh, 0.6)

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
    s.add('fx', 24, studio.white_riser(s.bar * 2, 500, 12000), 0.7)
    s.rev_crash(32)
    s.add('fx', 32, s._memo('crash', studio.crash), 0.55)
    # inside: 2-step
    s.section('Drop', 8)
    drop(8, 16)
    s.section('Verse', 24)
    two_step(24, 4, kick=False)
    two_step(28, 12)
    bassline(24, 16)
    stabs(32, 8, 0.45)
    s.vocal(96.5, door(13, 16), 1.0, -0.15, 0.25, 0.3, processed=True)
    s.chops(104, riff, cx, gain=0.9, verb=0.15, dly=0.25)
    s.vocal(112.5, h.clip("I'm the plus one", 0), 1.0, 0.1, 0.2, 0.35)
    s.chops(120, riff_hi, cx, gain=0.85, verb=0.15, dly=0.25)
    s.chops(136, riff, cx, gain=0.9, verb=0.15, dly=0.2)
    s.vocal(140.5, yrmpo(1), 1.0, 0, 0.2, 0.35)
    s.chops(152, riff_hi, cx, gain=0.85, verb=0.15, dly=0.25)
    s.fill(39, gh, 0.6)
    s.section('Breakdown', 40)
    for i in range(6):
        c = prog[(40 + i) % 4]
        s.chord('music', 160 + i * 4, C[c], s.bar, 'saw', 5, 0.012, (1400, 900), 1.0, 0.45, 0.6, 0.3, 0.3)
    s.level(160, 184, -2.5)
    s.vocal(160.0, chant_b, 1.0, 0, 0.5, 0.35)
    s.chops(176, riff, cx, gain=0.9, verb=0.5, dly=0.3, stretch=2)
    s.build(46, 2, sn, hp=700)
    s.rev_crash(192)
    s.vocal(188.25, door(10, 12), 1.0, 0, 0.2, 0.2, processed=True)
    # drop 2: 8 bars of 2-step, then the switch to four to the floor
    s.section('Drop 2', 48)
    drop(48, 24, 'mixed')
    for b in (56, 64):
        s.chops(b * 4 + 16, riff_hi, cx, gain=0.45, verb=0.2, pan=0.35)
        s.add('fx', b * 4, s._memo('crash', studio.crash), 0.45)
    # outro: the door shuts behind us, and the next one's already waiting
    s.section('Outro', 72)
    two_step(72, 8)
    bassline(72, 8)
    s.chops(304, riff, cx, gain=0.8, verb=0.3, dly=0.3)
    s.sweeps += [(b, 304, 320, 18000, 220, 'lp') for b in ('drums', 'sub', 'bass', 'music')]
    outside(80, 8)
    s.vocal(328.5, door(17, 17), 1.0, -0.15, 0.15, processed=True)
    s.vocal(336.5, door(18, 18), 1.0, -0.15, 0.3, 0.2, processed=True)
    s.add('sub', 0, studio.sub_line(timed(s, subs), 1.0, s.n, drive=1.4, glide=0.06), 1.0)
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
    s = Full(174, 112)                      # straight: DnB drums sit on the grid
    s.jit = 0.7
    h = Her('04_cant_hear_you')
    y = words('you')
    k = studio.kick(61.7, 230, 0.022, 0.1, hold=0.012, click=0.45, knock=0.55, knock_f=95, drive=1.8)   # B1, short, punch ~95 Hz
    snA = studio.snare(200, 0.07, 0.16, 1600, 12000, crack=0.6, mix=0.55)                                # body 200 Hz, crack, tail
    snB = studio.snare(200 * 2 ** (14 / 1200), 0.07, 0.17, 1600, 12000, crack=0.6, mix=0.55)            # 14 cents up: no two alike
    gh = studio.snare(210, 0.03, 0.07, 1800, 9000, crack=0.2)
    ch, oh, sh, rd = studio.hat(0.035), studio.hat(0.2, True), studio.shaker(0.03), studio.ride(0.35)
    pad = [N('E3'), N('G3'), N('B3'), N('D4'), N('F#4')]
    KC = {'Em9': [N('E3'), N('G3'), N('B3'), N('D4'), N('F#4')], 'Cmaj7': [N('C3'), N('E3'), N('G3'), N('B3')],
          'G': [N('G3'), N('B3'), N('D4'), N('F#4')], 'D': [N('D3'), N('F#3'), N('A3'), N('E4')]}
    roll = [(k, 'x.........x.....', 1.0, 0, 'kick'), (snA, '....x...........', 1.0, 0, 'duck'), (snB, '............x...', 1.0, 0, 'duck'),
            (gh, '.......4.4.....4', 0.85, 0, None), (ch, '4.7.4.7.4.7.4.7.', 0.45, 0.2, None, 'tops'),
            (sh, '5353535353535353', 0.35, -0.25, None, 'tops')]
    seq1 = [(N('E1'), 2), (N('G1'), 1), (N('D2'), 1), (N('E1'), 2), (N('C2'), 1), (N('D2'), 1)]
    seq2 = [(N('C2'), 2), (N('D2'), 2), (N('E1'), 2), (N('G1'), 1), (N('D2'), 1)]
    # roots on 1, 4, 9 and 11, the octave on 7, pickups on 15-16; nothing new where the snares land
    RH = [(0, 0, 3), (3, 0, 3), (6, 12, 2), (8, 0, 2), (10, 0, 4), (14, 7, 1), (15, 10, 1)]
    subs, reese1, reese2 = [], [], []

    def bass(bar0, seq, dest):
        bar = bar0
        for m, l in seq:
            subs.append((bar * 4, m, l * 4))
            for j in range(l):
                for st_, iv, ln in RH:
                    dest.append(((bar + j) * 4 + st_ / 4, m + 12 + iv, ln / 4))
            bar += l

    def drop(bar0, bars, seqs, dest, stepper=False):
        s.kit(bar0, bars, roll)
        s.kit(bar0 + 8, bars - 8, [(rd, '7.5.7.5.7.5.7.5.', 0.3, 0.35, None, 'tops')])     # the ride from bar 9
        for b in range(bar0 + 1, bar0 + bars, 2):
            s.pat('kick', k, '..o.............', 1, b, 0.9)
        if stepper:
            for b in range(bar0 + 3, bar0 + bars, 4):
                s.pat('kick', k, '.......o........', 1, b, 1.0, mark='kick')
        for b in range(bar0, bar0 + bars, 8):
            bass(b, seqs[((b - bar0) // 8) % len(seqs)], dest)
            s.fill(b + 7, gh, 0.5)
            if b > bar0:
                s.rev_crash(b * 4, 2.0, 0.35)
                s.add('fx', b * 4, s._memo('crash', studio.crash), 0.35)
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
    s.pat('tops', ch, '4.7.4.7.4.7.4.7.', 11, 4, 0.4, 0.2)
    s.pat('drums', snA, '........o.......', 7, 8, 0.35)
    s.vocal(2.0, you(0, 1), 0.95, -0.2, 0.35, processed=True)
    s.vocal(8.0, you(2, 4), 0.95, -0.2, 0.35, processed=True)
    s.vocal(13.0, h.clip('WHAT', 0, post=0.2), 1.0, 0.2, 0.35)
    s.vocal(16.0, you(5, 7), 1.0, -0.2, 0.35, processed=True)
    s.vocal(24.0, you(8, 9), 1.0, -0.2, 0.35, processed=True)
    s.vocal(32.0, h.clip("I CAN'T HEAR YOU", 0, post=0.3), 1.05, 0.2, 0.4, 0.3)
    s.add('fx', 44, studio.white_riser(s.bar * 4), 0.8)
    # the last bar drops to a hiss; she answers in a whisper
    s.mutes.append((('drums', 'music', 'fx'), 60, 64))
    s.add('amb', 60, gb.ff(gb.noise(int(s.bar * SR)), 'highpass=f=6000') * np.linspace(0.02, 0.1, int(s.bar * SR)), 1.0)
    s.vocal(60.5, h.clip('but I feel you', 1, post=0.4), 0.95, 0, 0.6, 0.3)
    s.add('fx', 64, s._memo('crash', studio.crash), 0.6)
    s.add('fx', 64, studio.impact(41.2), 0.5)
    s.section('Drop', 16)
    drop(16, 32, [seq1, seq1, seq2, seq1], reese1)
    s.lead(64, sung)
    stabs(96)
    s.vocal(104.5, h.clip("I can't hear you... but I feel you", 0, post=0.35), 1.0, 0, 0.2, 0.3)
    s.vocal(120.0, you(14, 16), 1.0, -0.15, 0.3, 0.45, processed=True)
    s.lead(128, sung, third=3, key=4)
    stabs(160)
    s.vocal(168.5, h.clip("I can't hear you... but I feel you", 0, post=0.35), 1.0, 0, 0.2, 0.3)
    s.lead(176, sung)
    # breakdown: keys, no drums; she keeps answering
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
    s.build(60, 4, snA, gap=1.0, hp=800)
    s.vocal(248.0, you(17, 21), 1.0, 0, 0.3, 0.2, processed=True)
    # drop 2: a brighter, faster-moving reese and a stepper kick every 4th bar
    s.section('Drop 2', 64)
    s.add('fx', 256, studio.impact(41.2), 0.5)
    drop(64, 32, [seq2, seq1, seq2, seq1], reese2, stepper=True)
    s.vocal(256.0, h.clip("I CAN'T HEAR YOU", 0, post=0.3), 1.05, 0, 0.4, 0.4)
    s.lead(272, sung, third=3, key=4)
    stabs(304)
    s.vocal(312.5, h.clip("I can't hear you... but I feel you", 0, post=0.35), 1.0, 0, 0.2, 0.3)
    s.vocal(328.0, you(14, 16), 1.0, -0.15, 0.3, 0.45, processed=True)
    s.lead(336, sung, third=3, key=4)
    stabs(368)
    s.section('Outro', 96)
    s.pat('tops', ch, '4.7.4.7.4.7.4.7.', 8, 96, 0.4, 0.2)
    s.pat('drums', snA, '........o.......', 8, 96, 0.35)
    for b in (96, 100, 104, 108):
        s.chord('music', b * 4, pad, s.bar * 4, 'saw', 7, 0.014, (900, 900), 1.0, 0.45, 0.2, 0.6, 0.8)
    s.vocal(400.0, shout, 0.85, 0, 0.7, 0.5)
    s.vocal(424.5, h.clip('but I feel you', 1, post=0.6), 0.9, 0, 0.7, 0.4)
    s.add('bass', 0, studio.reese_line(reese1, s.beat, s.n, cents=35, cutoff=1300, lfo_hz=2.9), 1.0)
    s.add('bass', 0, studio.reese_line(reese2, s.beat, s.n, cents=38, cutoff=2100, lfo_hz=5.8, drive=3.0), 1.0)
    s.add('sub', 0, studio.sub_line(subs, s.beat, s.n, drive=1.3, glide=0.04), 1.0)
    return s


# ------------------------------------------------------------------ 6 Don't Let It End: acid techno, 130, G minor, 96 bars
def dont_let_it_end():
    s = Full(130, 96, swing=0.04)           # 52%: barely
    s.jit = 0.7
    cr = Crowd()
    L = cr.lines
    k = studio.kick(49.0, 220, 0.05, 0.26, hold=0.03, click=0.35, knock=0.3, drive=2.0)      # G1, saturated
    cl = studio.clap(4, 0.01, 0.12, 1100, 0.8)
    ch, oh, rd, sh = studio.hat(0.04), studio.hat(0.14, True), studio.ride(0.25), studio.shaker(0.03)
    tm, sn = studio.tom(110, 0.12), studio.snare(200, 0.05, 0.12, 1300)
    PC = {'Gm9': [N('G3'), N('Bb3'), N('D4'), N('F4'), N('A4')], 'Ebmaj7': [N('Eb3'), N('G3'), N('Bb3'), N('D4')],
          'Cm9': [N('C3'), N('Eb3'), N('G3'), N('Bb3'), N('D4')], 'D7': [N('D3'), N('F#3'), N('A3'), N('C4')]}
    s.section('Intro', 0)
    # drums: add one element every 8-16 bars, hold some back for the peaks
    s.kit(0, 48, [(k, 'x...x...x...x...', 1.0, 0, 'kick')])
    s.kit(64, 28, [(k, 'x...x...x...x...', 1.0, 0, 'kick')])
    for b0, n in ((4, 44), (64, 24)):
        s.kit(b0, n, [(oh, '..x...x...x...x.', 0.4, 0.1, None, 'tops')])
    for b0, n in ((8, 40), (64, 20)):
        s.kit(b0, n, [(cl, '....x.......x...', 0.7, 0, None), (cl, '...............2', 0.7, 0.2, None)])
    for b0, n in ((16, 32), (64, 16)):
        s.kit(b0, n, [(ch, '3373337333733373', 0.32, -0.2, None, 'tops'), (sh, '..6...4...6...4.', 0.4, 0.3, None, 'tops')])
    for b0, n in ((32, 16), (64, 16)):
        s.kit(b0, n, [(rd, '7.4.7.4.7.4.7.4.', 0.32, -0.3, None, 'tops'), (k, '...2.......2....', 1.0, 0, None, 'kick'),
                      (tm, '3232323232323232', 0.22, 0.2, None)])
    s.kit(80, 16, [(sh, '..6...4...6...4.', 0.4, 0.3, None, 'tops')])
    # acid: one 16-step pattern on G, an octave up so 50-60 Hz stays the kick's; the knob creeps, then snaps back
    G = N('G2')
    P = [(0, 0, 0), (0, 0, 1), (12, 1, 0), None, (0, 0, 0), (3, 0, 0), None, (0, 1, 0),
         (5, 0, 0), (0, 0, 1), (10, 1, 0), None, (0, 0, 0), (0, 0, 0), (7, 0, 1), (12, 1, 0)]
    pat = [(G + p[0], p[1], p[2]) if p else None for p in P]
    b_start, b_end = 64, 352
    nsteps = (b_end - b_start) * 4
    seq = [pat[i % 16] for i in range(nsteps)]
    n_ac = int(nsteps * s.beat / 4 * SR) + int(0.2 * SR)
    knob = np.full(n_ac, 300.0)
    for b0, b1, f0, f1 in ((64, 128, 300, 900), (128, 192, 500, 2000), (192, 256, 500, 500), (256, 320, 700, 2600), (320, 352, 1600, 300)):
        i0, i1 = int((b0 - b_start) * s.beat * SR), min(n_ac, int((b1 - b_start) * s.beat * SR))
        knob[i0:i1] = f0 * (f1 / f0) ** np.linspace(0, 1, i1 - i0)
    acid = studio.acid(seq, s.beat / 4, knob, res=0.82, env_oct=2.3, decay=0.45, drive=2.2, wet=0.6)
    acid = studio.sat(studio.eq(acid, ('hp', 85), ('hp', 85), ('peak', 750, 0.8, 2.5), ('peak', 3000, 0.8, -1.5), ('lp', 9000)), 1.5, 0.5)
    g = np.ones(len(acid))
    m0, m1, f = int((192 - b_start) * s.beat * SR), int((256 - b_start) * s.beat * SR), int(s.beat * SR)
    g[m0 - f:m0] = np.linspace(1, 0, f) ** 2
    g[m0:m1] = 0
    acid = acid * g
    acid[-int(0.25 * SR):] *= np.linspace(1, 0, int(0.25 * SR)) ** 2
    s.add('acid', b_start, acid, 1.0)
    echo = studio.eq(gb.delay(acid, s.beat * 0.75, 0.35, 5), ('hp', 400), ('lp', 6000))
    s.add('acid', b_start, echo, 0.22)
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
    s.add('fx', 120, studio.white_riser(s.bar * 2), 0.6)
    s.rev_crash(128)
    s.add('fx', 128, s._memo('crash', studio.crash), 0.5)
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
    # the rumble: the kick through a dark reverb, low-passed, follows the kick wherever it plays
    s.add('sub', 0, studio.rumble(s.buses['kick'].mean(0), 2.0, 200, 1.8), 1.0)
    return s


# ------------------------------------------------------------------ 7 Say It Back: voice note into 2-step, 140, Db major, 88 bars
def say_it_back():
    s = Full(140, 88, swing=0.14)           # 57%
    s.jit = 0.8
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
    kL = studio.kick(51.9, 160, 0.04, 0.32, hold=0.04, click=0.15, knock=0.25, drive=1.4)     # long, 808-like, Ab1
    kS = studio.kick(69.3, 240, 0.02, 0.07, hold=0.01, click=0.35, knock=0.4, drive=1.8)      # short, 909-like, Db2
    sn, rm = studio.snare(205, 0.05, 0.13, 1300, 10000, crack=0.45), studio.rim(1700)
    ch, oh = studio.hat(0.03, f_hp=3000), studio.hat(0.14, True, f_hp=3000)
    tb = studio.shaker(0.03, 0.004, 9000)                                                      # tambourine-ish 16ths
    two = [(kL, 'x...............', 1.0, 0, 'kick'), (kS, '..........x.....', 0.85, 0, 'kick'),
           (sn, '....x.......x...', 0.8, 0, 'duck'), (rm, '....x.......x...', 0.35, -0.3, None),
           (ch, '..x...x...x...x.', 0.4, 0.25, None, 'tops'), (tb, '3242324232423242', 0.3, -0.3, None, 'tops'),
           (oh, '..............x.', 0.25, 0, None, 'tops')]
    ghost = [(kS, '.......5........', 1.0, 0, None, 'kick')]

    def drums(bar0, bars, parts=two):
        s.kit(bar0, bars, parts)
        for bar in range(bar0, bar0 + bars):
            if bar % 4 >= 2:                # bars 3-4 of every 4: 16th hats come in, their velocity moving
                s.pat('tops', ch, '4637463746374637', 1, bar, 0.28, 0.25)

    def keys(bar0, bars, gain=0.55):
        for bar in range(bar0, bar0 + bars):
            s.keys('music', bar * 4, C[prog[bar % 4]], s.bar * 1.02, gain, 0.45, 0.7)

    def bass(bar0, bars):
        for bar in range(bar0, bar0 + bars):
            for st, l in [(0, 5), (6, 3), (10, 5)]:
                m = R[prog[bar % 4]]
                s.add('sub', bar * 4 + st / 4, s._memo(('sib', m, l), lambda m=m, l=l: studio.sub(m, l * s.beat / 4, drive=1.5, release=0.04)), 1.0)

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
    s.kit(8, 6, [(ch, '.xox.xoxx.ox.xox', 0.25, 0.25, None, 'tops'), (rm, '...x......x.....', 0.3, -0.3, None)])
    bass(12, 4)
    s.vocal(36.0, whisper, 1.0, 0, 0.5, 0.3)
    s.chops(48, ily(('F4', 'Eb4', 'Db4')), cx, gain=0.9, verb=0.6, dly=0.35, stretch=1.5)
    s.build(14, 2, sn, hp=500)
    s.section('Drop', 16)
    drums(16, 16)
    s.kit(17, 15, ghost)
    keys(16, 16, 0.8)
    bass(16, 16)
    phrase(16)
    phrase(24)
    s.add('fx', 96, s._memo('crash', studio.crash), 0.35)
    s.section('Break', 32)
    keys(32, 8, 0.6)
    pads(32, 8)
    s.level(128, 160, -3.0)
    s.vocal(132.5, tail, 0.9, 0, 0.4, 0.4, processed=True)
    s.chops(144, ily(('F4', 'Eb4', 'Db4')), cx, gain=0.95, verb=0.7, dly=0.4, stretch=2)
    s.chops(152, ily(('Ab4', 'F4', 'Eb4')), cx, gain=0.95, verb=0.7, dly=0.4, stretch=2)
    s.section('Build', 40)
    keys(40, 8, 0.7)
    s.kit(40, 6, [(ch, '.xox.xoxx.ox.xox', 0.25, 0.25, None, 'tops'), (kL, 'x.......x.......', 0.7, 0, 'kick')])
    bass(44, 4)
    s.vocal(164.0, whisper, 1.0, 0, 0.5, 0.3)
    s.vocal(176.0, whisper, 0.9, 0, 0.6, 0.4)
    s.build(46, 2, sn, hp=500)
    s.rev_crash(192)
    s.section('Drop 2', 48)
    drums(48, 24)
    s.kit(49, 23, ghost)
    keys(48, 24, 0.8)
    pads(48, 24)
    bass(48, 24)
    phrase(48, extra=True)
    phrase(56, extra=True)
    phrase(64, extra=True)
    for b in (56, 64):
        s.add('fx', b * 4, s._memo('crash', studio.crash), 0.35)
    s.section('Outro', 72)
    keys(72, 16, 0.6)
    drums(72, 4)
    bass(72, 4)
    s.chops(288, sib(('F4', 'Eb4', 'Db4')), cx, gain=0.9, verb=0.6, dly=0.4)
    s.vocal(311.5, end, 0.95, 0, 0.3, 0.3, processed=True)
    return s


# ------------------------------------------------------------------ mixes, from the genre research
# Levels are each bus's loudness while it plays (dB); EQ lists replace the mixer's defaults for that bus.
# Tuned from the stems against the research targets: band balance vs 500-2k, slope, vocal over the beat.
DRUMS_EQ = (('hp', 110), ('peak', 400, 1.0, -2.0))
VOX = lambda lowmid=-2.0, pres=1.5, air=2.0, hp=95: (('hp', hp), ('peak', 300, 1.2, lowmid), ('peak', 3200, 1.0, pres), ('high', 10000, air))
TRACKS = {
    1: ('01-out-of-office', out_of_office, dict(
        levels=dict(kick=-14.5, drums=-19.5, tops=-27.5, sub=-16.5, bass=-19.0, music=-21.5, vox=-14.0, fx=-25.0, amb=-27.0),
        vox_eq=VOX(lowmid=-3.5), drums_eq=DRUMS_EQ + (('peak', 3500, 0.8, -1.5),),
        sc=dict(depth=7.0, release=0.11, buses=dict(sub=1.0, bass=0.9, music=0.5, fx=0.4, mverb=0.5, vverb=0.4)),
        verb=dict(seconds=1.9, pre=0.03, rel=-12, eq=(('hp', 200), ('lp', 8000))),
        master=dict(lufs=-8.0, clip_db=2.5))),
    2: ('02-golden-hour', golden_hour, dict(
        levels=dict(kick=-15.5, drums=-19.0, tops=-26.0, sub=-13.0, music=-22.0, lead=-24.0, vox=-13.0, fx=-25.0, amb=-27.0),
        sub_lp=180,
        sc=dict(depth=6.0, release=0.12, buses=dict(sub=1.0, music=0.5, lead=0.4, fx=0.4, mverb=0.5, vverb=0.3)),
        master=dict(lufs=-8.5, target=dict(sub=3.5)))),     # the key puts most of the sub above 60 Hz
    3: ('03-plus-one', plus_one, dict(
        levels=dict(kick=-14.0, drums=-19.5, tops=-28.5, sub=-16.5, bass=-22.0, music=-22.0, vox=-14.0, fx=-25.0, amb=-24.0),
        vox_eq=VOX(lowmid=-4.5, hp=130), drums_eq=DRUMS_EQ + (('peak', 3500, 0.8, -2.5), ('high', 8000, -2.0)),
        bass_eq=(('hp', 140), ('peak', 900, 1.0, 2.0)), bass_mono=200,
        music_eq=(('hp', 200), ('peak', 900, 1.2, -2.0)),
        sc=dict(depth=7.0, release=0.1, buses=dict(sub=(1.0, 'kick', 0.1), bass=(0.8, 'kick', 0.1), music=0.5, fx=0.4, mverb=0.5, vverb=0.3)),
        master=dict(lufs=-8.0))),
    4: ('04-cant-hear-you', cant_hear_you, dict(
        levels=dict(kick=-15.5, drums=-18.5, tops=-27.0, sub=-13.5, bass=-20.0, music=-22.5, vox=-14.0, fx=-25.0, amb=-30.0),
        vox_eq=VOX(pres=-1.5), drums_eq=DRUMS_EQ + (('high', 8000, -2.5),),
        sub_lp=125, bass_eq=(('hp', 90),), bass_mono=150, music_mono=150, drums_comp=(-24, 4, 5, 70, 0.4),
        sc=dict(depth=8.0, curve=1.5, buses=dict(sub=(1.0, 'kick', 0.045), bass=(0.5, 'duck', 0.086), music=(0.5, 'both', 0.12),
                                                  fx=0.3, mverb=0.5, vverb=0.3)),
        dly=dict(beats=0.75, fb=0.45, rel=-15, eq=(('hp', 700), ('lp', 2500))),
        verb=dict(seconds=2.6, pre=0.02, rel=-13, eq=(('hp', 250), ('lp', 6000))),
        master=dict(lufs=-7.8, clip_db=3.0, mono_hz=140, target=dict(sub=7.0, bass=5.0, upmid=-2.5, air=-6.0)))),
    6: ('06-dont-let-it-end', dont_let_it_end, dict(
        levels=dict(kick=-13.5, drums=-20.0, tops=-27.0, sub=-19.0, acid=-19.5, music=-19.5, vox=-14.5, fx=-25.0, amb=-27.0),
        vox_eq=VOX(lowmid=-3.5), drums_eq=DRUMS_EQ + (('peak', 3500, 0.8, -2.0),),
        sub_lp=200,
        sc=dict(depth=7.0, release=0.15, buses=dict(sub=1.0, acid=0.35, music=0.5, fx=0.4, mverb=0.6, vverb=0.4)),
        master=dict(lufs=-7.8, clip_db=3.0, mono_hz=100))),
    7: ('07-say-it-back', say_it_back, dict(
        levels=dict(kick=-14.5, drums=-20.0, tops=-27.0, sub=-18.5, music=-20.5, vox=-14.0, fx=-26.0, amb=-28.0),
        vox_eq=VOX(pres=-2.5, air=0.0, hp=100), music_eq=(('hp', 220), ('peak', 350, 1.0, -3.0), ('peak', 1200, 0.8, 2.5)),
        sc=dict(depth=5.5, release=0.115, buses=dict(sub=1.0, music=1.0, tops=0.35, fx=0.4, mverb=0.6, vverb=0.3)),
        verb=dict(seconds=2.6, pre=0.04, rel=-10, eq=(('hp', 200), ('lp', 5000))),
        master=dict(lufs=-9.0))),
}

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    stems = os.environ.get('NLB_STEMS')     # a folder: each song's processed stems go in a subfolder
    for i in [int(a) for a in sys.argv[1:]] or list(TRACKS):
        name, fn, cfg = TRACKS[i]
        t = time.time()
        gb.RNG = np.random.default_rng(7)
        print(f'{name} ...', flush=True)
        if stems:
            os.environ['NLB_STEMS'] = os.path.join(stems, name)
        s = fn()
        y = s.finish(studio_cfg=cfg)
        gb.write(OUT + name + '.wav', y)
        gb.write(OUT + name + '.premaster.wav', s.premaster * (studio.lin(-6.0) / np.abs(s.premaster).max()))
        json.dump({'bpm': s.bpm, 'bar': s.bar, 'sections': [(n, b, round(b * s.bar, 2)) for n, b in s.secs]},
                  open(OUT + name + '.json', 'w'))
        secs = '  '.join(f'{n} {int(b * s.bar // 60)}:{int(b * s.bar % 60):02d}' for n, b in s.secs)
        print(f'   {len(y[0]) / SR / 60:.2f} min, peak {np.abs(y).max():.3f}, {time.time() - t:.0f} s\n   {secs}', flush=True)

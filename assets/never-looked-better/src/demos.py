"""Hook demos for Never Looked Better. python3 -I demos.py [track numbers...]

Reads the one-take vocals in ../vocals and writes WAVs to $NLB_OUT (default: a temp folder).
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib'))
import numpy as np  # noqa: E402
import gb  # noqa: E402
import vox  # noqa: E402
import vt  # noqa: E402

SR = gb.SR
V = os.path.join(HERE, '..', 'vocals') + os.sep
OUT = os.environ.get('NLB_OUT', os.path.join(tempfile.gettempdir(), 'never-looked-better')) + os.sep
N = gb.note


# ------------------------------------------------------------------ sources
class Her:
    def __init__(self, name):
        self.x = vt.read(f'{V}her_{name}.mp3')
        al = json.load(open(f'{V}her_{name}.timing.json'))['alignment']
        self.ch, self.st, self.en = al['characters'], al['character_start_times_seconds'], al['character_end_times_seconds']
        self.low = ''.join(self.ch).lower()

    def idx(self, phrase, occ=0, start=0):
        i = start - 1
        for _ in range(occ + 1):
            i = self.low.find(phrase.lower(), i + 1)
            assert i >= 0, phrase
        return i

    def span(self, phrase, occ=0, start=0):
        i = self.idx(phrase, occ, start)
        k = [c for c in range(i, i + len(phrase)) if self.ch[c].strip()]
        return self.st[k[0]], self.en[k[-1]]

    def sub(self, container, occ, part, part_occ=0):
        return self.span(part, part_occ, self.idx(container, occ))

    def clip(self, phrase, occ=0, pre=0.05, post=0.14, start=0):
        a, b = self.span(phrase, occ, start)
        return vox.cut(self.x, max(0, a - pre), b + post, 0.004, min(0.05, post * 0.6)), min(pre, a)

    def range(self, a, b, pre=0.05, post=0.14):
        return vox.cut(self.x, max(0, a - pre), b + post, 0.004, min(0.05, post * 0.6)), min(pre, a)


class Words:
    def __init__(self, mp3, stt):
        self.x = vt.read(V + mp3)
        self.w = [w for w in json.load(open(V + stt))['words'] if w.get('type') == 'word']

    def clip(self, i0, i1, pre=0.05, post=0.16):
        a, b = self.w[i0]['start'], self.w[i1]['end']
        return vox.cut(self.x, max(0, a - pre), b + post, 0.004, 0.05), min(pre, a)


def onset(x, thr=0.12):
    h = int(0.01 * SR)
    r = np.array([np.sqrt(np.mean(x[i:i + h] ** 2)) for i in range(0, len(x) - h, h)])
    return float(np.argmax(r > thr * r.max()) * 0.01) if len(r) else 0.0


# ------------------------------------------------------------------ helpers
class Song(gb.Track):
    def __init__(self, bpm, bars, swing=0.0):
        super().__init__(bpm, bars, swing, tail=3.0)
        self.kicks = []
        self.ducks = []
        self.total_bars = bars

    def pat(self, bus, sound, steps, bars, start=0, gain=1.0, pan=0.0, mark=None):
        for bar in range(start, start + bars):
            for k, c in enumerate(steps):
                if c in 'xXo':
                    beat = bar * 4 + k / 4
                    g = gain * (0.5 if c == 'o' else 1.2 if c == 'X' else 1.0)
                    self.add(bus, beat, sound, g, pan)
                    if mark == 'kick':
                        self.kicks.append(self.time(beat))
                    elif mark == 'duck':
                        self.ducks.append(self.time(beat))

    def vocal(self, beat, clip, gain=1.0, pan=0.0, verb=0.0, dly=0.0, bus='vox', processed=False):
        y, lead = clip if isinstance(clip, tuple) else (clip, 0.0)
        if not processed:
            y = vox.chain(y)
        sec = self.time(beat) - lead
        if np.ndim(y) == 2:
            self.add(bus, None, y, gain, sec=sec)
            mono = y.mean(0)
        else:
            self.add(bus, None, y, gain, pan, sec=sec)
            mono = y
        if verb:
            self.add('vrev', None, mono, gain * verb, sec=sec)
        if dly:
            self.add('vdly', None, mono, gain * dly, sec=sec)

    def chord(self, bus, beat, notes, dur, kind='saw', voices=3, spread=0.008, cutoff=(2500, 500), decay=0.12,
              gain=1.0, verb=0.0, res=0.2, attack=0.004, release=0.06):
        n = int(dur * SR)
        y = np.zeros(n)
        for m in notes:
            y += gb.voice(kind, m, dur, voices, spread)[:n]
        t = gb.t_(n)
        cut = cutoff[1] + (cutoff[0] - cutoff[1]) * np.exp(-t / decay)
        y = gb.svf(y / len(notes), cut, res)
        e = np.minimum(t / attack, 1)
        r = int(release * SR)
        e[-r:] *= np.linspace(1, 0, r)
        y = y * e
        st = gb.widen(y, 9, 0.6)
        self.add(bus, beat, st, gain)
        if verb:
            self.add('mrev', beat, y, gain * verb)

    def keys(self, bus, beat, notes, dur, gain=1.0, verb=0.3, bright=1.0):
        n = int(dur * SR)
        y = sum(gb.fm_keys(m, dur, bright) for m in notes) / len(notes)
        r = int(0.08 * SR)
        y[-r:] *= np.linspace(1, 0, r)
        self.add(bus, beat, gb.widen(y, 7, 0.5), gain)
        if verb:
            self.add('mrev', beat, y, gain * verb)

    def bass(self, beat, m, dur, kind='saw', cutoff=(1200, 220), decay=0.06, res=0.35, drive=1.8, sub=0.6,
             gain=1.0, glide_from=None, bus='bass'):
        n = int(dur * SR)
        y = gb.voice(kind, m, dur, 1, 0, glide_from)[:n]
        t = gb.t_(n)
        y = gb.svf(y, cutoff[1] + (cutoff[0] - cutoff[1]) * np.exp(-t / decay), res)
        s = np.sin(2 * np.pi * np.cumsum(np.full(n, gb.hz(m))) / SR)
        y = gb.sat(y + sub * s, drive)
        e = np.minimum(t / 0.003, 1)
        r = min(int(0.03 * SR), n // 3)
        e[-r:] *= np.linspace(1, 0, r)
        self.add(bus, beat, y * e, gain)


def active_db(x, floor=-45):
    m = np.abs(x).max(0) if np.ndim(x) == 2 else np.abs(x)
    h = int(0.05 * SR)
    if len(m) < h:
        return -120
    env = np.sqrt(np.convolve(m ** 2, np.ones(h) / h, 'same'))
    sel = env > env.max() * 10 ** (floor / 20)
    if not sel.any():
        return -120
    xx = x[:, sel] if np.ndim(x) == 2 else x[sel]
    return 20 * np.log10(np.sqrt(np.mean(xx ** 2)) + 1e-12)


LEVELS = dict(drums=-15.5, bass=-17.0, music=-20.0, vox=-14.5, fx=-24.0, amb=-26.0)


def mixdown(s, levels=None, verb_rel=-11, dly_rel=-14, mverb_rel=-12, pump=0.55, pump_buses=('bass', 'music'),
            duck_db=3.0, verb_s=2.3, dly_beats=0.75, report=True):
    lv = dict(LEVELS, **(levels or {}))
    B = s.buses
    if s.kicks and pump:
        g = gb.pump(s.n, s.kicks + s.ducks, pump, 0.17)
        for b in pump_buses:
            if b in B:
                B[b] *= g
    for name, target in lv.items():
        if name in B and np.abs(B[name]).max() > 0:
            B[name] *= 10 ** ((target - active_db(B[name])) / 20)
    if 'vrev' in B:
        w = gb.reverb(B.pop('vrev').mean(0), verb_s)
        B['vverb'] = w * 10 ** ((lv['vox'] + verb_rel - active_db(w)) / 20)
    if 'vdly' in B:
        d = gb.delay(B.pop('vdly').mean(0), s.beat * dly_beats, 0.45, 6)
        B['vdelay'] = d * 10 ** ((lv['vox'] + dly_rel - active_db(d)) / 20)
    if 'mrev' in B:
        w = gb.reverb(B.pop('mrev').mean(0), 2.0, seed=5)
        B['mverb'] = w * 10 ** ((lv['music'] + mverb_rel - active_db(w)) / 20)
    # the vocal pushes the music down a little, so the words always sit on top
    if 'vox' in B and duck_db:
        e = np.abs(B['vox']).max(0)
        e = gb.onepole_lp(e, 8)
        e = np.clip(e / (e.max() + 1e-9) * 2.5, 0, 1)
        g = 10 ** (-duck_db * e / 20)
        for b in ('music', 'mverb', 'fx'):
            if b in B:
                B[b] *= g
    mix = sum(B.values())
    if report:
        print('   ' + '  '.join(f'{k} {active_db(v):.1f}' for k, v in B.items()))
    return gb.master(mix, -10.0)


def tuned_chops(s, beat0, items, chops, base=None, formant='preserved', gain=1.0, verb=0.1, dly=0.0, pan=0.0):
    """items: (step, chop_name, midi, length_in_steps); chops: name -> mono audio"""
    for step, name, m, length in items:
        c = chops[name]
        med = vox.median_midi(c)
        semis = 0 if np.isnan(med) else m - med
        y = vox.shift(c, semis, formant)
        y = y[:int(length * s.beat / 4 * SR)]
        r = min(int(0.012 * SR), len(y) // 3)
        y[-r:] *= np.linspace(1, 0, r)
        s.vocal(beat0 + step / 4, (y, 0.0), gain, pan, verb, dly)


def bars_chords(s, bus, start, prog, notes_of, dur_bars=1, **kw):
    for i, ch in enumerate(prog):
        s.chord(bus, (start + i * dur_bars) * 4, notes_of[ch], dur_bars * s.bar, **kw)


# ------------------------------------------------------------------ 1 Out of Office: tech house, 126, A minor
def out_of_office():
    s = Song(126, 12)
    h = Her('01_out_of_office')
    r = Words('receptionist.mp3', 'receptionist.timing.json')
    k, cl, oh, ch, sh, rm = gb.kick('house'), gb.clap(), gb.hat(True), gb.hat(), gb.shaker(), gb.rim()
    s.pat('drums', k, 'x...x...x...x...', 12, 0, 1.0, mark='kick')
    s.pat('drums', sh, 'oxoxoxoxoxoxoxox', 12, 0, 0.35, 0.2)
    s.pat('drums', rm, '...x.......x..x.', 4, 0, 0.35, -0.3)
    s.pat('drums', cl, '....x.......x...', 8, 4, 0.8)
    s.pat('drums', oh, '..x...x...x...x.', 8, 4, 0.5, 0.1)
    s.pat('drums', ch, 'xoxoxoxoxoxoxoxo', 8, 4, 0.25, -0.15)
    s.pat('drums', rm, '...x..x....x..x.', 8, 4, 0.4, -0.3)
    s.add('fx', 16, gb.crash(), 0.6)
    s.add('fx', 8, gb.riser(s.bar * 2), 0.8)
    # the intro opens up like a door to the club
    d = s.buses['drums']
    n4 = int(s.time(16) * SR)
    cut = np.concatenate([300 * (16000 / 300) ** (np.arange(n4) / n4), np.full(s.n - n4, 18000)])
    s.buses['drums'] = np.stack([gb.svf(d[0], cut, 0.1), gb.svf(d[1], cut, 0.1)])
    chords = {'Am9': [N('A3'), N('C4'), N('E4'), N('G4'), N('B4')], 'Fmaj9': [N('F3'), N('A3'), N('C4'), N('E4'), N('G4')]}
    for bar in range(12):
        name = 'Am9' if bar % 2 == 0 else 'Fmaj9'
        if bar < 4:
            if bar % 2 == 0:
                s.chord('music', bar * 4, chords['Am9'], s.bar * 2, 'saw', 5, 0.012, (1100, 700), 1.0, 0.4, 0.5, 0.3, 0.6)
            continue
        for step in (3, 10):
            s.chord('music', bar * 4 + step / 4, chords[name], 0.22, 'saw', 3, 0.01, (3200, 500), 0.07, 0.6, 0.35, 0.3)
        root = N('A1') if name == 'Am9' else N('F1')
        for step, m in [(2, root), (6, root), (7, root + 12), (10, root), (14, root if bar % 2 == 0 else N('G1'))]:
            s.bass(bar * 4 + step / 4, m, 0.2)
    # receptionist: the auto-reply, read through a phone
    rp = lambda i0, i1: (vox.phone(r.clip(i0, i1)[0]), r.clip(i0, i1)[1])
    s.vocal(0.5, rp(0, 4), 0.9, 0, 0.15, processed=True)
    s.vocal(4.25, rp(5, 11), 0.9, 0, 0.15, processed=True)
    s.vocal(8.25, rp(12, 15), 0.9, 0, 0.15, processed=True)
    s.vocal(12.5, rp(16, 16), 0.9, 0, 0.4, 0.3, processed=True)
    # her: the hook, in the pocket (the off-beat of 1)
    s.vocal(14.5, h.clip('Out of office', 2), 0.8, 0, 0.6)                 # whispered pickup
    s.vocal(16.5, h.clip('Out of office', 0), 1.0, 0, 0.15)
    s.vocal(20.5, h.clip('out of my mind', 0, post=0.3), 1.0, 0, 0.2, 0.4)
    sa, sb = h.span('Out of office', 3)[0], h.span('mind', 3)[1]
    sung = vox.autotune(h.range(sa, sb, 0.05, 0.3)[0], 9, 'minor')
    s.vocal(24.0, (sung, 0.05), 1.0, 0, 0.25, 0.25)
    s.vocal(24.0, (vox.double(vox.chain(sung)), 0.05), 0.6, processed=True)
    # bar 8: "out-of, out-of, out-of office" chopped and tuned to A minor, then the shout
    a0 = h.span('Out of office', 1)[0]
    of = h.span('office', 1)
    chops = {'out of': vox.cut(h.x, a0 - 0.02, of[0] - 0.01, 0.003, 0.01), 'office': vox.cut(h.x, of[0] - 0.02, of[1] + 0.1, 0.003, 0.03)}
    tuned_chops(s, 32, [(0, 'out of', N('A3'), 2), (2, 'out of', N('C4'), 2), (4, 'out of', N('E4'), 2),
                        (6, 'office', N('D4'), 6), (12, 'out of', N('C4'), 2), (14, 'out of', N('A3'), 2)], chops, verb=0.15, dly=0.2)
    s.vocal(36.5, h.clip('Out of my mind', 2, post=0.3), 1.0, 0, 0.3, 0.45)
    # bars 10-11: the sung line again with a third above, then the whisper
    s.vocal(40.0, (sung, 0.05), 1.0, 0, 0.25, 0.25)
    third = vox.autotune(vox.shift(sung, 3), 9, 'minor')
    s.vocal(40.0, (third, 0.05), 0.45, 0.35, 0.2)
    s.vocal(46.5, h.clip('Out of office', 2, post=0.4), 0.8, 0, 0.8, 0.5)
    return mixdown(s)


# ------------------------------------------------------------------ 2 Golden Hour: moombahton, 105, B minor
def golden_hour():
    s = Song(105, 9)
    h = Her('02_golden_hour')
    prog = ['Bm', 'G', 'D', 'A']
    C = {'Bm': [N('B3'), N('D4'), N('F#4')], 'G': [N('G3'), N('B3'), N('D4')], 'D': [N('D4'), N('F#4'), N('A4')],
         'A': [N('A3'), N('C#4'), N('E4')]}
    R = {'Bm': N('B1'), 'G': N('G1'), 'D': N('D2'), 'A': N('A1')}
    k, sn, sh, rm, tm = gb.kick('moom'), gb.snare('house'), gb.shaker(), gb.rim(), gb.tom(210)
    s.pat('drums', k, 'x...x...x...x...', 8, 1, 1.0, mark='kick')
    s.pat('drums', sn, '...x..x....x..x.', 8, 1, 0.65)
    s.pat('drums', rm, '...x..x....x..x.', 8, 1, 0.3, 0.3)
    s.pat('drums', sh, 'x.x.x.x.x.x.x.x.', 8, 1, 0.35, -0.25)
    s.pat('drums', tm, '.............x.x', 2, 4, 0.4, 0.2)
    s.add('fx', 0.2, gb.riser(s.bar * 0.95), 0.7)
    s.add('fx', 16, gb.riser(s.bar), 0.8)
    s.add('fx', 20, gb.crash(), 0.55)
    s.chord('music', 0, C['Bm'] + [N('A4')], s.bar, 'saw', 5, 0.012, (1400, 900), 1.0, 0.5, 0.5, 0.25, 0.4)
    for bar in range(1, 9):
        ch = prog[(bar - 1) % 4]
        arp = C[ch] + [C[ch][0] + 12, C[ch][1] + 12]
        for st in range(8):
            y = gb.pluck(arp[[0, 2, 1, 3, 2, 4, 3, 1][st]], 0.4, 0.8)
            s.add('music', bar * 4 + st / 2, gb.widen(y, 6, 0.5), 0.45)
            s.add('mrev', bar * 4 + st / 2, y, 0.1)
        s.chord('music', bar * 4, C[ch], s.bar, 'saw', 5, 0.012, (1500, 1100), 1.0, 0.35, 0.2, 0.08, 0.2)
        if bar >= 5:
            for st, l in [(0, 3), (6, 2), (8, 3), (14, 2)]:
                s.bass(bar * 4 + st / 4, R[ch], l * s.beat / 4 * 1.6, 'sine', (900, 300), 0.08, 0.1, 2.0, 0.8)
        else:
            s.bass(bar * 4, R[ch], s.bar * 0.9, 'sine', (500, 300), 0.2, 0.1, 1.5, 0.8, 0.7)
    # intro: the French tag, whispered
    s.vocal(1.0, h.clip("À l'heure dorée", 0, post=0.4), 0.75, 0, 0.6, 0.4)
    # hook: the sung line, tuned to B minor, with a double
    a, b = h.span('Meet me at golden hour', 1)
    sung = vox.autotune(h.range(a, b, 0.05, 0.4)[0], 11, 'minor')
    s.vocal(4.5, (sung, 0.05), 1.0, 0, 0.3, 0.2)
    s.vocal(4.5, (vox.double(vox.chain(sung)), 0.05), 0.55, processed=True)
    s.vocal(12.5, h.clip('Meet me... at golden hour', 0, post=0.3), 1.0, 0, 0.25, 0.35)
    # drop: "gol-den hour" chopped into the lead, an octave up (the pitched vocal lead)
    sp = lambda w: h.sub('Meet me at golden hour', 1, w)
    gol = (sp('gol')[0], sp('golden')[0] + (sp('golden')[1] - sp('golden')[0]) * 0.5)
    chops = {
        'meet': vox.cut(h.x, sp('meet')[0] - 0.02, sp('meet')[1] + 0.03, 0.003, 0.01),
        'me': vox.cut(h.x, h.sub('Meet me at golden hour', 1, 'me', 1)[0] - 0.01, h.sub('Meet me at golden hour', 1, 'me', 1)[1] + 0.03, 0.003, 0.01),
        'gol': vox.cut(h.x, gol[0] - 0.02, gol[1], 0.003, 0.01),
        'den': vox.cut(h.x, gol[1], sp('golden')[1] + 0.02, 0.003, 0.01),
        'hour': vox.cut(h.x, sp('hour')[0] - 0.01, sp('hour')[1] + 0.25, 0.003, 0.05),
    }
    A = [(0, 'gol', N('F#5'), 2), (2, 'den', N('F#5'), 2), (4, 'hour', N('E5'), 4), (8, 'gol', N('D5'), 2),
         (10, 'den', N('E5'), 2), (12, 'hour', N('B4'), 4)]
    Bm = [(0, 'meet', N('D5'), 2), (2, 'me', N('E5'), 1), (3, 'gol', N('F#5'), 3), (6, 'den', N('A5'), 2),
          (8, 'hour', N('F#5'), 6)]
    for bar in (5, 7):
        tuned_chops(s, bar * 4, A, chops, formant='shifted', gain=0.95, verb=0.15, dly=0.15)
        tuned_chops(s, bar * 4 + 4, Bm, chops, formant='shifted', gain=0.95, verb=0.15, dly=0.2)
    return mixdown(s, dict(music=-21.0))


# ------------------------------------------------------------------ 3 Plus One: UK garage / bassline, 132, F# minor
def plus_one():
    s = Song(132, 12, swing=0.16)
    h = Her('03_plus_one')
    d = Words('door.mp3', 'door.timing.json')
    C = {'F#m7': [N('F#3'), N('A3'), N('C#4'), N('E4')], 'Dmaj7': [N('D3'), N('F#3'), N('A3'), N('C#4')],
         'E': [N('E3'), N('G#3'), N('B3'), N('E4')], 'C#m7': [N('C#3'), N('E3'), N('G#3'), N('B3')]}
    R = {'F#m7': N('F#1'), 'Dmaj7': N('D1'), 'E': N('E1'), 'C#m7': N('C#2')}
    prog = ['F#m7', 'Dmaj7', 'E', 'C#m7']
    k, sn, cl, ch, oh, rm = gb.kick('house'), gb.snare('house'), gb.clap(), gb.hat(), gb.hat(True), gb.rim()
    # outside: the club through the wall
    s.pat('inside', k, 'x...x...x...x...', 4, 0, 1.0)
    for bar in range(4):
        c = prog[bar % 4]
        s.bass(bar * 4, R[c] + 12, s.bar * 0.9, 'square', (600, 300), 0.2, 0.2, 1.5, 0.5, bus='inside')
    ins = s.buses.pop('inside')
    s.buses['amb'] = np.stack([gb.ff(ins[0], 'lowpass=f=220,lowpass=f=220'), gb.ff(ins[1], 'lowpass=f=220,lowpass=f=220')])
    s.add('fx', 12, gb.riser(s.bar, 500, 12000), 0.7)
    s.add('fx', 16, gb.crash(), 0.55)
    # inside: 2-step
    s.pat('drums', k, 'x.........x.....', 8, 4, 1.0, mark='kick')
    s.pat('drums', k, '.......x........', 4, 5, 0.7, mark='kick')
    s.pat('drums', sn, '....x.......x...', 8, 4, 0.7)
    s.pat('drums', cl, '....x.......x...', 8, 4, 0.6, mark='duck')
    s.pat('drums', ch, '.xoxx.ox.xoxx.ox', 8, 4, 0.35, 0.2)
    s.pat('drums', oh, '..............x.', 8, 4, 0.35, -0.2)
    s.pat('drums', rm, '...x.....x....x.', 8, 4, 0.35, -0.35)
    for bar in range(4, 12):
        c = prog[bar % 4]
        r0 = R[c]
        for st, m, l in [(0, r0 + 12, 3), (3, r0, 2), (6, r0 + 12, 2), (8, r0 + 24, 1), (10, r0 + 12, 3), (14, r0 + 7 + 12, 2)]:
            s.bass(bar * 4 + st / 4, m, l * s.beat / 4 * 1.1, 'square', (1800, 260), 0.07, 0.45, 2.2, 0.55)
        for st in (2, 7, 11):
            s.chord('music', bar * 4 + st / 4, C[c], 0.2, 'square', 2, 0.006, (2400, 700), 0.06, 0.55, 0.25, 0.2)
    # the door
    door = lambda i0, i1: (vox.chain(d.clip(i0, i1)[0], air=1.0), d.clip(i0, i1)[1])
    s.vocal(0.5, door(0, 0), 1.0, -0.15, 0.12, processed=True)
    s.vocal(3.0, h.clip("I'm the plus one", 0), 1.0, 0.15, 0.12)
    s.vocal(5.75, door(6, 8), 1.0, -0.15, 0.12, processed=True)
    a = h.span("plus one", 0)[1] + 0.12
    s.vocal(8.5, h.range(a, h.span('Hers', 0)[1], 0.0, 0.2), 1.0, 0.15, 0.12)
    s.vocal(12.5, door(9, 9), 1.0, -0.15, 0.12, processed=True)
    s.vocal(14.0, door(10, 12), 1.0, -0.15, 0.2, processed=True)
    # hook: the chant, stacked like a crowd of friends
    chant_a = h.clip('Plus one. Plus one. You\'re my plus one', 0, post=0.25)
    chant_b = h.clip('Plus one... plus one... you\'re my plus one', 0, post=0.25)
    gang = lambda c: (vox.double(vox.chain(c[0]), 12, (18, 27), 0.6)
                      + 0.35 * np.stack([vox.chain(vox.shift(c[0], -12))] * 2), c[1])
    s.vocal(16.0, chant_a, 1.0, 0, 0.15, 0.2)
    s.vocal(16.0, gang(chant_a), 0.6, processed=True)
    # bar 6: "plus one" chopped into the riff
    pa = h.idx('Plus one... plus one')
    p1, o1 = h.span('plus', 0, pa), h.span('one', 0, pa)
    chops = {'plus': vox.cut(h.x, p1[0] - 0.02, p1[1] + 0.02, 0.003, 0.01), 'one': vox.cut(h.x, o1[0] - 0.02, o1[1] + 0.08, 0.003, 0.02)}
    riff = [(0, 'plus', N('F#4'), 2), (2, 'one', N('A4'), 2), (4, 'plus', N('C#5'), 2), (6, 'one', N('B4'), 3),
            (10, 'plus', N('A4'), 2), (12, 'one', N('F#4'), 4)]
    tuned_chops(s, 24, riff, chops, gain=0.95, verb=0.12, dly=0.2)
    s.vocal(28.5, h.clip("you're my plus one", 1, post=0.3), 1.0, 0, 0.2, 0.35)
    s.vocal(32.0, chant_b, 1.0, 0, 0.15, 0.2)
    s.vocal(32.0, gang(chant_b), 0.6, processed=True)
    tuned_chops(s, 40, riff, chops, gain=0.95, verb=0.12, dly=0.2)
    s.vocal(44.5, h.clip("you're my plus one", 0, post=0.4), 1.0, 0, 0.3, 0.5)
    return mixdown(s, dict(amb=-22.0))


# ------------------------------------------------------------------ 4 Can't Hear You: drum & bass, 174, E minor
def cant_hear_you():
    s = Song(174, 14)
    h = Her('04_cant_hear_you')
    y = Words('you.mp3', 'you.timing.json')
    k, sn, ch, oh, sh = gb.kick('dnb'), gb.snare('dnb'), gb.hat(), gb.hat(True), gb.shaker()
    # intro: pad and a thin, high break, the room around the shouting
    s.chord('music', 0, [N('E3'), N('G3'), N('B3'), N('D4'), N('F#4')], s.bar * 5.5, 'saw', 7, 0.014, (900, 900), 1.0, 0.45, 0.2, 0.6, 0.8)
    s.pat('drums', ch, 'x.x.x.x.x.x.x.x.', 5, 0, 0.3, 0.2)
    s.pat('drums', sn, '....o.......o..o', 4, 1, 0.35)
    s.add('fx', 16, gb.riser(s.bar * 1.5), 0.8)
    s.add('fx', 24, gb.crash(), 0.6)
    s.add('fx', 24, gb.downlifter(1.2), 0.5)
    # drop
    s.pat('drums', k, 'x.........x.....', 8, 6, 1.0, mark='kick')
    s.pat('drums', k, '..x.............', 4, 7, 0.6)
    s.pat('drums', sn, '....x.......x...', 8, 6, 0.95, mark='duck')
    s.pat('drums', sn, '.......o.o....o.', 8, 6, 0.3)
    s.pat('drums', ch, '..x...x...x...x.', 8, 6, 0.4, 0.2)
    s.pat('drums', sh, 'xoxoxoxoxoxoxoxo', 8, 6, 0.25, -0.2)
    s.pat('drums', oh, '..............x.', 8, 6, 0.3, 0.3)
    lfo = lambda n: 700 + 450 * np.sin(2 * np.pi * 0.7 * gb.t_(n))
    for bar, m, l in [(6, N('E1'), 2), (8, N('G1'), 1), (9, N('D1'), 1), (10, N('E1'), 2), (12, N('C1'), 1), (13, N('D1'), 1)]:
        n = int(l * s.bar * SR)
        r = gb.voice('saw', m, l * s.bar, 2, 0.011)[:n]
        r = gb.svf(r, lfo(n), 0.3)
        sub = np.sin(2 * np.pi * gb.hz(m) * gb.t_(n))
        z = gb.sat(r * 1.4 + sub * 0.7, 2.4)
        z[-int(0.02 * SR):] *= np.linspace(1, 0, int(0.02 * SR))
        s.add('bass', bar * 4, z, 1.0)
    for bar in range(6, 14, 2):
        s.chord('music', bar * 4, [N('E4'), N('G4'), N('B4'), N('D5')], s.bar * 2, 'saw', 5, 0.012, (1200, 900), 1.0, 0.4, 0.2, 0.3, 0.3)
    you = lambda i0, i1: (vox.chain(y.clip(i0, i1)[0]), y.clip(i0, i1)[1])
    s.vocal(0.0, you(0, 1), 0.95, -0.2, 0.35, processed=True)
    s.vocal(4.0, you(2, 4), 0.95, -0.2, 0.35, processed=True)
    s.vocal(8.0, h.clip('WHAT', 0, post=0.2), 1.0, 0.2, 0.35)
    s.vocal(9.5, you(5, 7), 1.0, -0.2, 0.35, processed=True)
    s.vocal(13.5, you(8, 9), 1.0, -0.2, 0.35, processed=True)
    s.vocal(16.0, h.clip("I CAN'T HEAR YOU", 0, post=0.3), 1.05, 0.2, 0.4, 0.3)
    # the room drops to almost nothing, then: "...but I feel you"
    s.vocal(21.0, h.clip('but I feel you', 1, post=0.4), 0.95, 0, 0.6, 0.3)
    a, b = h.span("I can't hear you, but I feel you", 0)
    sung = vox.autotune(h.range(a, b, 0.05, 0.35)[0], 4, 'minor')
    s.vocal(24.0, (sung, 0.05), 1.0, 0, 0.25, 0.25)
    s.vocal(24.0, (vox.double(vox.chain(sung)), 0.05), 0.55, processed=True)
    shout = h.clip("CAN'T HEAR YOU", 0, pre=0.03, post=0.12)
    si = h.idx("I CAN'T HEAR YOU")
    cant = h.range(*h.span("can't", 0, si), 0.03, 0.06)
    hear = h.range(h.span('hear', 0, si)[0], h.span('you', 0, si)[1], 0.03, 0.12)
    for b_ in (32.0, 33.0):
        s.vocal(b_, cant, 0.85, 0, 0.1, 0.2)
    s.vocal(34.0, hear, 0.85, 0, 0.2, 0.35)
    s.vocal(36.5, h.clip("I can't hear you... but I feel you", 0, post=0.35), 1.0, 0, 0.2, 0.3)
    s.vocal(44.0, you(14, 16), 1.0, -0.15, 0.3, 0.45, processed=True)
    s.vocal(48.0, (sung, 0.05), 1.0, 0, 0.25, 0.25)
    up = vox.autotune(vox.shift(sung, 3), 4, 'minor')
    s.vocal(48.0, (up, 0.05), 0.45, 0.3, 0.2)
    s.vocal(56.0, shout, 0.85, 0, 0.7, 0.5)
    # the hiss before the drop: everything but the voice cut for the last half bar
    g = np.ones(s.n)
    i0, i1 = int(s.time(22) * SR), int(s.time(24) * SR)
    g[i0:i1] = 0.0
    for b_ in ('drums', 'music'):
        s.buses[b_] *= g
    s.add('fx', 22, gb.ff(gb.noise(int(s.beat * 2 * SR)), 'highpass=f=6000') * 0.08, 1.0)
    return mixdown(s, dict(bass=-16.0, drums=-15.0))


# ------------------------------------------------------------------ 6 Don't Let It End: techno, 130, G minor
def dont_let_it_end():
    s = Song(130, 12)
    cr = vt.read(V + 'crowd.mp3')
    segs = json.load(open(V + 'crowd.timing.json'))['voice_segments']
    lines = []
    for sg in segs:
        c = vox.cut(cr, sg['start_time_seconds'], min(len(cr) / SR, sg['end_time_seconds'] + 0.05), 0.004, 0.05)
        lines.append((c, onset(c)))
    k, cl, oh, ch, rm = gb.kick('techno'), gb.clap(), gb.hat(True), gb.hat(), gb.rim()
    s.pat('drums', k, 'x...x...x...x...', 12, 0, 1.0, mark='kick')
    s.pat('drums', oh, '..x...x...x...x.', 10, 2, 0.45, 0.1)
    s.pat('drums', ch, 'xoxxxoxxxoxxxoxx', 8, 4, 0.22, -0.2)
    s.pat('drums', cl, '....x.......x...', 8, 4, 0.6)
    s.pat('drums', rm, 'x..x..x..x..x...', 6, 6, 0.3, 0.4)
    # rumble: the kick's tail, smeared and low
    kb = s.buses['drums'].mean(0)
    rum = gb.ff(gb.reverb(kb, 1.4, 0.0, 600)[0], 'lowpass=f=130,lowpass=f=130')
    s.buses['bass'] = np.stack([rum, rum])
    # acid line, opening up across the whole demo
    seq = [N('G1'), N('G2'), N('Bb1'), N('G1'), N('F2'), N('G1'), N('D2'), N('G1'),
           N('G1'), N('Bb2'), N('G1'), N('C2'), N('G1'), N('D2'), N('F2'), N('G2')]
    acc = 'x..x..x...x..x.x'
    step = s.beat / 4
    start = int(s.time(8) * SR)
    n = int(10 * s.bar * SR)
    src = np.zeros(n)
    for i in range(10 * 16):
        m = seq[i % 16]
        a = int(i * step * SR)
        dur = step * (1.8 if acc[i % 16] == 'x' else 0.9)
        v = gb.voice('saw', m, dur)
        e = np.exp(-gb.t_(len(v)) / 0.09)
        src[a:a + len(v)] += (v * (1.0 if acc[i % 16] == 'x' else 0.7))[:max(0, min(len(v), n - a))]
    tt = gb.t_(n)
    base = 250 * (2600 / 250) ** (tt / tt[-1])
    pulse = np.zeros(n)
    for i in range(10 * 16):
        a = int(i * step * SR)
        L = min(int(step * 2 * SR), n - a)
        pulse[a:a + L] = np.maximum(pulse[a:a + L], (1.0 if acc[i % 16] == 'x' else 0.45) * np.exp(-gb.t_(L) / 0.07))
    acid = gb.sat(gb.svf(src, base * (1 + 3.5 * pulse), 0.88), 2.2)
    acid[-int(0.25 * SR):] *= np.linspace(1, 0, int(0.25 * SR)) ** 2
    acid_st = np.zeros((2, s.n))
    acid_st[:, start:start + n] = gb.widen(acid, 5, 0.3)[:, :min(n, s.n - start)]
    s.buses['music'] = acid_st
    s.add('fx', 28, gb.riser(s.bar * 2), 0.6)
    s.add('fx', 36, gb.crash(), 0.5)
    # one stranger per bar, each on the downbeat; then all of them at once
    for i in range(7):
        c, on = lines[i]
        s.vocal(4 + i * 4, (c, on), 1.0, [-0.5, 0.5, -0.3, 0.3, -0.6, 0.6, 0][i], 0.2, 0.3)
    pans = [-0.7, 0.7, -0.4, 0.4, -0.85, 0.85, 0]
    for bar in (8, 9, 10):
        for i in range(7):
            c, on = lines[i]
            s.vocal(bar * 4 + (i % 2) * 0.5, (c, on), 0.55, pans[i], 0.25, 0.1)
    c, on = lines[7]
    s.vocal(44.0, (c, on), 1.0, 0, 0.7, 0.4)
    return mixdown(s, dict(bass=-20.0, music=-19.0), pump=0.4)


# ------------------------------------------------------------------ 7 Say It Back: voice note into 2-step, 140, Db major
def say_it_back():
    s = Song(140, 15, swing=0.12)
    h = Her('07_say_it_back')
    C = {'Dbmaj9': [N('Db3'), N('F3'), N('Ab3'), N('C4'), N('Eb4')], 'Bbm9': [N('Bb2'), N('Db3'), N('F3'), N('Ab3'), N('C4')],
         'Gbmaj9': [N('Gb2'), N('Bb2'), N('Db3'), N('F3'), N('Ab3')], 'Ab': [N('Ab2'), N('C3'), N('Eb3'), N('Ab3'), N('Bb3')]}
    R = {'Dbmaj9': N('Db2'), 'Bbm9': N('Bb1'), 'Gbmaj9': N('Gb1'), 'Ab': N('Ab1')}
    prog = ['Dbmaj9', 'Bbm9', 'Gbmaj9', 'Ab']
    sfx = vt.read(V + 'sfx_dawn.mp3')
    amb = np.tile(sfx, 3)[:int(s.time(34) * SR)]
    amb[-int(1.5 * SR):] *= np.linspace(1, 0, int(1.5 * SR))
    s.add('amb', 0, gb.widen(amb, 11, 0.7), 1.0)
    for bar in range(1, 15):
        c = prog[(bar - 1) % 4]
        s.keys('music', bar * 4, C[c], s.bar * 1.02, 0.8 if bar >= 8 else 0.55, 0.45, 0.7)
    # the voice note: phone-compressed, as it was sent
    a = h.span("Hey... it's me", 0)[0]
    b = h.span("You don't have to say it back", 0)[1]
    note = vox.phone(h.range(a, b, 0.25, 0.4)[0])
    s.vocal(0.5, (note, 0.25), 1.0, 0, 0.12, processed=True)
    # then the whisper, close, with no phone in the way
    s.vocal(27.75, h.clip('Say it back... say it back', 0, post=0.5), 1.0, 0, 0.5, 0.3)
    s.add('fx', 28, gb.riser(s.bar, 400, 9000), 0.6)
    k, sn, ch, oh, rm = gb.kick('soft'), gb.snare('house'), gb.hat(), gb.hat(True), gb.rim()
    s.pat('drums', k, 'x.........x.....', 7, 8, 1.0, mark='kick')
    s.pat('drums', k, '.......x........', 3, 9, 0.6, mark='kick')
    s.pat('drums', sn, '....x.......x...', 7, 8, 0.75, mark='duck')
    s.pat('drums', ch, '.xox.xoxx.ox.xox', 7, 8, 0.3, 0.25)
    s.pat('drums', rm, '...x......x.....', 7, 8, 0.3, -0.3)
    s.pat('drums', oh, '..............x.', 7, 8, 0.25)
    for bar in range(8, 15):
        c = prog[(bar - 1) % 4]
        for st, l in [(0, 5), (6, 3), (10, 5)]:
            s.bass(bar * 4 + st / 4, R[c], l * s.beat / 4, 'sine', (600, 300), 0.1, 0.1, 1.6, 0.9)
    # "say it back", lifted out of the spoken line and tuned into a melody; reverb thrown on "back"
    pa = h.idx("You don't have to say it back")
    sy, it, bk = h.span('say', 0, pa), h.span('it', 0, pa + 18), h.span('back', 0, pa)
    chops = {'say': vox.cut(h.x, sy[0] - 0.02, sy[1] + 0.02, 0.003, 0.01), 'it': vox.cut(h.x, it[0] - 0.01, it[1] + 0.02, 0.003, 0.01),
             'back': vox.cut(h.x, bk[0] - 0.01, bk[1] + 0.12, 0.003, 0.04)}
    love = h.clip('I think... I love you', 0, post=0.3)
    for bar, notes in [(8, ('F4', 'Eb4', 'Db4')), (10, ('Ab4', 'F4', 'Eb4')), (12, ('F4', 'Eb4', 'Db4'))]:
        if bar != 10:
            tuned_chops(s, bar * 4, [(0, 'say', N(notes[0]), 2), (2, 'it', N(notes[1]), 2), (4, 'back', N(notes[2]), 6)], chops, gain=1.0, verb=0.5, dly=0.25)
        tuned_chops(s, bar * 4 + 4, [(0, 'say', N(notes[0]), 2), (2, 'it', N(notes[1]), 2), (4, 'back', N('Bb3') if bar != 10 else N('C4'), 6)], chops, gain=0.9, verb=0.5, dly=0.25)
    s.vocal(39.5, (vox.phone(love[0]), love[1]), 0.85, 0, 0.3, 0.3, processed=True)
    s.vocal(55.0, (vox.phone(love[0]), love[1]), 0.8, 0, 0.5, 0.4, processed=True)
    return mixdown(s, dict(amb=-24.0, music=-20.0, vox=-14.0), verb_rel=-9)


# ------------------------------------------------------------------ 8 Stay for Breakfast: lo-fi house, 118, Bb major
def stay_for_breakfast():
    s = Song(118, 10, swing=0.3)
    h = Her('08_stay_for_breakfast')
    C = {'Bbmaj9': [N('Bb2'), N('D3'), N('F3'), N('A3'), N('C4')], 'Gm9': [N('G2'), N('Bb2'), N('D3'), N('F3'), N('A3')],
         'Ebmaj9': [N('Eb3'), N('G3'), N('Bb3'), N('D4'), N('F4')], 'F7': [N('F2'), N('A2'), N('Eb3'), N('G3'), N('C4')]}
    R = {'Bbmaj9': N('Bb1'), 'Gm9': N('G1'), 'Ebmaj9': N('Eb2'), 'F7': N('F1')}
    prog = ['Bbmaj9', 'Gm9', 'Ebmaj9', 'F7']
    s.add('amb', 0, gb.widen(gb.crackle(s.n), 9, 0.6), 1.0)
    for bar in range(10):
        c = prog[bar % 4]
        for st, l in [(0, 6), (6, 4), (10, 6)]:
            s.keys('music', bar * 4 + st / 4, C[c], l * s.beat / 4 + 0.2, 0.6, 0.35, 0.8)
        if bar >= 2:
            for st, l in [(0, 3), (7, 2), (10, 4)]:
                s.bass(bar * 4 + st / 4, R[c], l * s.beat / 4, 'tri', (700, 250), 0.1, 0.15, 1.4, 0.8)
    k, cl, ch, oh, sh = gb.kick('boom'), gb.clap(0.1), gb.hat(), gb.hat(True), gb.shaker()
    s.pat('drums', k, 'x...x...x...x...', 8, 2, 1.0, mark='kick')
    s.pat('drums', cl, '....x.......x...', 8, 2, 0.6)
    s.pat('drums', ch, 'x.x.x.x.x.x.x.x.', 8, 2, 0.3, 0.2)
    s.pat('drums', oh, '..x...x...x...x.', 8, 2, 0.25, -0.2)
    s.pat('drums', sh, '.o.o.o.o.o.o.o.o', 8, 2, 0.2)
    s.buses['drums'] = gb.ff(s.buses['drums'], 'lowpass=f=7000', ch=2)
    s.vocal(2.0, h.clip('You burnt them again', 0, pre=1.0, post=0.3), 1.0, 0, 0.2)
    # the chipmunk-soul sample: her line up five semitones, voice and all, then into key, dusty
    a, b = h.span('Stay for breakfast... stay for breakfast... baby, stay', 0)
    line = h.range(a, b, 0.05, 0.3)[0]
    chip = vox.autotune(vox.shift(line, 5, 'shifted'), 10, 'major', 0.8)
    chip = gb.ff(chip, 'highpass=f=350,lowpass=f=6500,equalizer=f=1200:t=q:w=1:g=3')
    i1 = h.span('stay for breakfast', 1)[0] - a + 0.05
    i2 = h.span('baby', 0)[0] - a + 0.05
    sA = vox.cut(chip, 0, i1 - 0.03, 0.003, 0.03)
    sB = vox.cut(chip, i1 - 0.03, i2 - 0.03, 0.003, 0.03)
    sC = vox.cut(chip, i2 - 0.03, len(chip) / SR, 0.003, 0.1)
    for bar in (2, 6):
        s.vocal(bar * 4, (sA, 0.05), 0.9, -0.1, 0.25, 0.15)
        s.vocal(bar * 4 + 4, (sB, 0.03), 0.9, 0.1, 0.25, 0.15)
        s.vocal(bar * 4 + 8, (sA, 0.05), 0.9, -0.1, 0.25, 0.15)
        if bar == 6:
            s.vocal(bar * 4 + 12, (sC, 0.03), 0.9, 0.1, 0.35, 0.3)
    # her own voice, at her own pitch (gently tuned), answering the sample
    a, b = h.span('Stay for breakfast, baby, stay', 0)
    own = vox.autotune(h.range(a, b, 0.05, 0.35)[0], 10, 'major', 0.7)
    s.vocal(19.5, (own, 0.05), 0.9, 0, 0.3, 0.3)
    s.vocal(40.5, h.clip('You burnt them again', 0, pre=1.0, post=0.4), 0.8, 0, 0.5)
    return mixdown(s, dict(amb=-30.0, music=-19.0), pump=0.35)


# ------------------------------------------------------------------ 9 Is It Monday Where You Are?: R&B, 75, C minor
def monday():
    s = Song(75, 6)
    h = Her('09_monday')
    C = {'Cm9': [N('C3'), N('Eb3'), N('G3'), N('Bb3'), N('D4')], 'Abmaj7': [N('Ab2'), N('C3'), N('Eb3'), N('G3')],
         'Ebmaj7': [N('Eb3'), N('G3'), N('Bb3'), N('D4')], 'Bb6': [N('Bb2'), N('D3'), N('F3'), N('G3')]}
    R = {'Cm9': N('C2'), 'Abmaj7': N('Ab1'), 'Ebmaj7': N('Eb2'), 'Bb6': N('Bb1')}
    prog = ['Cm9', 'Abmaj7', 'Ebmaj7', 'Bb6', 'Cm9', 'Cm9']
    for bar in range(6):
        c = prog[bar]
        s.keys('music', bar * 4, C[c], s.bar, 0.6, 0.5, 0.6)
        s.chord('music', bar * 4, C[c], s.bar, 'saw', 5, 0.01, (900, 900), 1.0, 0.25, 0.15, 0.4, 0.5)
        if 1 <= bar <= 4:
            for st, l in [(0, 6), (7, 3), (10, 6)]:
                s.add('bass', bar * 4 + st / 4, gb.k808(R[c], l * s.beat / 4 + 0.05, 0.03, 2.0), 1.0)
    k, sn, ch, rm = gb.kick('boom'), gb.snare('trap'), gb.hat(), gb.rim()
    s.pat('drums', k, 'x......x..x.....', 4, 1, 0.8, mark='kick')
    s.pat('drums', sn, '........x.......', 4, 1, 0.9)
    s.pat('drums', ch, 'xoxoxoxoxoxoxoxo', 4, 1, 0.25, 0.25)
    for bar in (2, 4):
        for i in range(6):
            s.add('drums', bar * 4 + 3.5 + i / 12, ch, 0.18 + 0.03 * i, 0.25)
    s.pat('drums', rm, '....x.........x.', 4, 1, 0.25, -0.3)
    s.vocal(1.0, h.clip('I miss you already', 0, post=0.5), 0.9, 0, 0.5, 0.3)
    a, b = h.span('Is it Monday where you are', 1)
    sung = vox.autotune(h.range(a, b, 0.05, 0.45)[0], 0, 'minor')
    harm = vox.autotune(vox.shift(sung, -4), 0, 'minor')
    s.vocal(4.0, (sung, 0.05), 1.0, 0, 0.35, 0.3)
    s.vocal(4.0, (vox.double(vox.chain(sung), 7), 0.05), 0.5, processed=True)
    a, b = h.span('Is it Monday... where you are', 0)
    talk = vox.autotune(h.range(a, b, 0.05, 0.45)[0], 0, 'minor', 0.85)
    s.vocal(8.0, (talk, 0.05), 1.0, 0, 0.3, 0.45)
    s.vocal(12.0, (sung, 0.05), 1.0, 0, 0.35, 0.3)
    s.vocal(12.0, (harm, 0.05), 0.5, -0.3, 0.3)
    a, b = h.span('Is it Monday where you are', 0)
    first = vox.autotune(h.range(a, b, 0.05, 0.45)[0], 0, 'minor', 0.7)
    s.vocal(16.0, (first, 0.05), 0.95, 0, 0.5, 0.4)
    s.vocal(20.5, h.clip('I miss you already', 0, post=0.6), 0.85, 0, 0.8, 0.4)
    return mixdown(s, dict(bass=-16.0), pump=0.0, verb_s=2.8)


# ------------------------------------------------------------------ 10 Call In Sick: future bass, 150, F major
def call_in_sick():
    s = Song(150, 15)
    h = Her('10_call_in_sick')
    r = Words('receptionist.mp3', 'receptionist.timing.json')
    C = {'F': [N('F3'), N('A3'), N('C4'), N('E4')], 'C/E': [N('E3'), N('G3'), N('C4'), N('E4')],
         'Dm': [N('D3'), N('F3'), N('A3'), N('C4')], 'Bb': [N('Bb2'), N('D3'), N('F3'), N('A3')]}
    R = {'F': N('F1'), 'C/E': N('E1'), 'Dm': N('D1'), 'Bb': N('Bb1')}
    prog = ['F', 'C/E', 'Dm', 'Bb']
    s.chord('music', 0, C['F'], s.bar * 5, 'saw', 7, 0.012, (1000, 1000), 1.0, 0.5, 0.2, 0.8, 0.5)
    rp = lambda i0, i1: (vox.phone(r.clip(i0, i1)[0]), r.clip(i0, i1)[1])
    s.vocal(0.5, rp(22, 29), 0.95, 0, 0.15, processed=True)
    s.vocal(6.75, rp(38, 40), 0.95, 0, 0.3, 0.3, processed=True)
    s.vocal(10.0, h.clip('Call in sick', 0, post=0.25), 1.0, 0, 0.25, 0.35)
    s.vocal(13.5, h.clip('Call in sick... stay with me', 0, post=0.3), 1.0, 0, 0.25, 0.3)
    s.vocal(20.0, h.clip('CALL IN SICK', 2, post=0.3), 1.05, 0, 0.35, 0.4)
    sn = gb.snare('house')
    for i in range(16):
        s.add('drums', 12 + i * 0.5 if i < 8 else 16 + (i - 8) * 0.25, sn, 0.25 + 0.04 * i)
    s.add('fx', 12, gb.riser(s.bar * 2), 0.8)
    s.add('fx', 20, gb.crash(), 0.6)
    k, sn2, ch, oh = gb.kick('house'), gb.snare('trap'), gb.hat(), gb.hat(True)
    s.pat('drums', k, 'x.....x...x.....', 8, 5, 1.0, mark='kick')
    s.pat('drums', sn2, '........x.......', 8, 5, 1.0, mark='duck')
    s.pat('drums', ch, 'x.x.x.x.x.x.xxx.', 8, 5, 0.3, 0.2)
    s.pat('drums', oh, '....x.......x...', 8, 5, 0.2, -0.2)
    s.add('fx', 52, gb.downlifter(2.0), 0.5)
    for bar in range(5, 14):
        c = prog[(bar - 5) % 4]
        s.chord('music', bar * 4, [m + 12 for m in C[c]] + C[c], s.bar, 'saw', 7, 0.016, (5000, 2200), 0.25, 0.55, 0.3, 0.3)
        s.bass(bar * 4, R[c], s.bar * 0.95, 'sine', (500, 300), 0.2, 0.1, 1.6, 0.9)
        s.bass(bar * 4 + 2.5, R[c], s.beat * 1.4, 'sine', (500, 300), 0.2, 0.1, 1.6, 0.9)
    # the vocal-chop lead, an octave up: call / in / sick ... stay / with / me
    pa = h.idx('Call in sick... stay with me')
    w = {x: h.span(x, 0, pa) for x in ['call', 'in', 'sick', 'stay', 'with', 'me']}
    w['in'] = h.span(' in', 0, pa)
    chops = {x: vox.cut(h.x, a - 0.02, b + (0.12 if x in ('sick', 'me') else 0.03), 0.003, 0.012) for x, (a, b) in w.items()}
    A = [(0, 'call', N('A5'), 2), (2, 'in', N('G5'), 1), (3, 'sick', N('F5'), 4), (8, 'stay', N('C6'), 2), (10, 'with', N('A5'), 2), (12, 'me', N('G5'), 4)]
    B = [(0, 'call', N('F5'), 2), (2, 'in', N('G5'), 1), (3, 'sick', N('A5'), 4), (8, 'stay', N('C6'), 2), (10, 'with', N('D6'), 2), (12, 'me', N('C6'), 4)]
    for beat, pat in ((24, B), (28, A), (32, B)):
        tuned_chops(s, beat, pat, chops, formant='shifted', gain=0.9, verb=0.15, dly=0.2)
    a, b = h.span('Love never looked better... with you', 0)
    reprise = vox.autotune(h.range(a, b, 0.05, 0.5)[0], 5, 'major')
    s.vocal(36.0, (reprise, 0.05), 1.0, 0, 0.3, 0.3)
    s.vocal(36.0, (vox.double(vox.chain(reprise)), 0.05), 0.5, processed=True)
    tuned_chops(s, 44, A, chops, formant='shifted', gain=0.8, verb=0.2, dly=0.2)
    s.vocal(48.0, (reprise, 0.05), 1.0, 0, 0.45, 0.35)
    s.vocal(48.0, (vox.autotune(vox.shift(reprise, 4), 5, 'major'), 0.05), 0.45, 0.3, 0.3)
    return mixdown(s, dict(music=-18.5), pump=0.7, pump_buses=('music', 'bass'))


TRACKS = {1: ('01-out-of-office', out_of_office), 2: ('02-golden-hour', golden_hour), 3: ('03-plus-one', plus_one),
          4: ('04-cant-hear-you', cant_hear_you), 6: ('06-dont-let-it-end', dont_let_it_end),
          7: ('07-say-it-back', say_it_back), 8: ('08-stay-for-breakfast', stay_for_breakfast),
          9: ('09-monday', monday), 10: ('10-call-in-sick', call_in_sick)}

if __name__ == '__main__':
    import time
    os.makedirs(OUT, exist_ok=True)
    which = [int(a) for a in sys.argv[1:]] or list(TRACKS)
    for i in which:
        name, fn = TRACKS[i]
        t = time.time()
        gb.RNG = np.random.default_rng(7)  # each demo renders the same however many run together
        print(f'{name} ...')
        y = fn()
        gb.write(OUT + name + '.wav', y)
        print(f'   {len(y[0]) / SR:.1f} s, peak {np.abs(y).max():.3f}, rendered in {time.time() - t:.0f} s')

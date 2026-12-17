"""Make a spoken take sing a written melody: the guide vocal for ElevenLabs' Voice Changer v2 (singing mode).

A sung line is its text with the syllables marked, and one note per syllable:

    guide(take, para, "Raw milk from the La/caune ewe,", [(0, 1, 'A3'), (1, .5, 'C4'), ...], beat_s)

Words split at spaces, syllables inside a word at "/" or "-" ("eigh/ty-six" is three). A note is
(beat, beats, pitch): the beat it starts on (from the start of the line), how long it lasts, and a note
name or MIDI number. A syllable can hold several notes (a melisma): give a tuple of notes for it.

Where each word is in the take comes from ElevenLabs' forced alignment (aligned_chars); where each
syllable's vowel is inside its word comes from the sound itself (syllable_times). Every syllable is split
into its onset consonants, its vowel and its coda. On the melody, the vowel starts on the note (singers put
the vowel on the beat), the onset comes just before it, the vowel is stretched (WSOLA) to fill the note and
the coda closes it; rests are silent. Then every vowel is rebuilt at its note (resynth: the voice's own
spectral envelope played by a harmonic series at the new pitch), gliding between notes that touch and adding
a delayed vibrato to the long ones. PSOLA (how='psola') is the other way: fine on clean voices, lost on
gravelly ones. Formants stay where they are, so it is still the same voice. It sounds like a robot singing,
which is all a guide has to be: the Voice Changer re-sings it.
"""
import json
import os
import re

import numpy as np

import gb
import vox
import vt

SR = gb.SR
VOWELS = set('aeiouyàáâäãåæèéêëìíîïòóôöõøœùúûü')


# ------------------------------------------------------------------ where every syllable is in the take
def para_chars(timing_path, para):
    """The characters of one paragraph of a text-to-speech file, tags left out: [(char, t0, t1)].
    para: the paragraph's index, or the start of its text"""
    d = json.load(open(timing_path))
    a = d['alignment']
    chars, t0s, t1s = a['characters'], a['character_start_times_seconds'], a['character_end_times_seconds']
    text = ''.join(chars)
    starts, k = [], 0
    for p in text.split('\n\n'):
        starts.append((k, k + len(p)))
        k += len(p) + 2

    def tagless(lo, hi):
        out, depth = [], 0
        for i in range(lo, hi):
            c = chars[i]
            if c == '[':
                depth += 1
            elif c == ']':
                depth -= 1
            elif depth == 0:
                out.append((c, t0s[i], t1s[i]))
        while out and not out[0][0].strip():
            out.pop(0)
        return out

    if isinstance(para, int):
        return tagless(*starts[para])
    key = letters(para)
    for lo, hi in starts:
        got = tagless(lo, hi)
        if letters(''.join(c for c, _, _ in got)).startswith(key):
            return got
    raise KeyError(para)


def aligned_chars(align_path, para_k):
    """The characters of paragraph para_k of a forced-alignment file: [(char, t0, t1)]"""
    a = json.load(open(align_path))
    paras, cur = [], []
    chars = a['characters']
    i = 0
    while i < len(chars):
        c = chars[i]['text']
        if c == '\n' and i + 1 < len(chars) and chars[i + 1]['text'] == '\n':
            paras.append(cur)
            cur = []
            i += 2
            continue
        cur.append((c, chars[i]['start'], chars[i]['end']))
        i += 1
    paras.append(cur)
    return paras[para_k]


def letters(s):
    return ''.join(c for c in s.lower() if c.isalpha())


def split_syllables(lyric):
    """'Raw milk from the La/caune ewe' -> ['raw', 'milk', 'from', 'the', 'la', 'caune', 'ewe']"""
    out = []
    for word in lyric.split():
        for part in re.split(r'[/\-]', word):
            lt = letters(part)
            if lt:
                out.append(lt)
    return out


def nucleus(syl):
    """(start, end) letter indices of a syllable's vowel: its first group of vowels ('y' before a vowel is a
    consonant, as in 'you')"""
    i = 0
    while i < len(syl):
        c = syl[i]
        if c in VOWELS and not (c == 'y' and i + 1 < len(syl) and syl[i + 1] in VOWELS):
            break
        i += 1
    if i == len(syl):
        return 0, len(syl)
    j = i
    while j < len(syl) and syl[j] in VOWELS:
        j += 1
    return i, j


def words_of(lyric):
    """'Raw milk from the La/caune ewe,' -> [['raw'], ['milk'], ['from'], ['the'], ['la', 'caune'], ['ewe']]"""
    out = []
    for word in lyric.split():
        parts = [letters(p) for p in re.split(r'[/\-]', word)]
        parts = [p for p in parts if p]
        if parts:
            out.append(parts)
    return out


def band_db(x, lo, hi, hop=0.005, smooth=5):
    """Loudness of one band in dB every hop seconds, smoothed over `smooth` frames"""
    y = gb.ff(x, f'highpass=f={lo},highpass=f={lo},lowpass=f={hi},lowpass=f={hi}')
    h = int(round(hop * SR))                    # frames of h samples: times are i * h / SR, not i * hop
    n = len(y) // h
    e = (y[:n * h].reshape(n, h) ** 2).mean(1)
    w = np.hanning(smooth + 2)[1:-1]
    e = np.convolve(e, w / w.sum(), 'same')
    return 10 * np.log10(e + 1e-12)


def coda_onset(syl):
    """How many consonant letters a syllable has after its vowel, and before it"""
    i, j = nucleus(syl)
    return len(syl) - j, i


def syllable_times(x, chars, lyric, hop=0.005):
    """For each syllable: [a, v0, v1, b, letters] in seconds in the take x: its start, its vowel, its end.

    chars come from ElevenLabs' forced alignment (aligned_chars), which puts every word where it is, to a
    few hundredths of a second, but inside a word gives its letters only rough shares. So the words come from
    the alignment, and the syllables inside each word from the sound: a vowel is where the low band (120 Hz-
    1 kHz) is strong and the hiss band (2.5-8 kHz, where s, f, sh and t live) is not; a word of k syllables
    has its k most prominent vowel peaks, each vowel the run of vowel-like sound around its peak within 10 dB
    of it; the consonants between two vowels are shared out by the letters (the 's t' between 'the' and
    'stone' go to 'stone')."""
    hop = int(round(hop * SR)) / SR             # 0.005 s is 220.5 samples: use the hop the frames really have
    ws = words_of(lyric)
    seq = [(c.lower(), t0, t1) for c, t0, t1 in chars if c.isalpha()]
    spans, k = [], 0
    for parts in ws:
        lt = ''.join(parts)
        got = seq[k:k + len(lt)]
        if ''.join(c for c, _, _ in got) != lt:
            raise ValueError(f'word {lt!r} does not match the take at letter {k}: {"".join(c for c, _, _ in seq[k:k + 14])!r}')
        spans.append([got[0][1], got[-1][2], got])
        k += len(lt)
    lo_t, hi_t = max(0.0, spans[0][0] - 0.3), min(len(x) / SR, spans[-1][1] + 0.3)
    low = band_db(x, 120, 1000, hop)
    high = band_db(x, 2500, 8000, hop)
    i_a, i_z = int(lo_t / hop), min(len(low), int(hi_t / hop))
    top_l, top_h = np.percentile(low[i_a:i_z], 99), np.percentile(high[i_a:i_z], 99)
    sm = np.convolve(low, np.ones(5) / 5, 'same')
    vowelish = (sm > top_l - 26) & (low - high > (top_l - top_h) - 14)
    out = []
    for w, (parts, (wa, wb, got)) in enumerate(zip(ws, spans)):
        prev_end = spans[w - 1][1] if w else lo_t
        next_start = spans[w + 1][0] if w + 1 < len(ws) else hi_t
        a = max(prev_end, wa - 0.03)
        b = min(next_start, wb + 0.03)
        j0, j1 = int(a / hop), max(int(a / hop) + 4, int(b / hop))
        seg, vw = sm[j0:j1], vowelish[j0:j1]
        kk = len(parts)
        cand = []
        for i in range(1, len(seg) - 1):
            if vw[i] and seg[i] >= seg[i - 1] and seg[i] > seg[i + 1]:
                cand.append((seg[i], i))
        cand.sort(reverse=True)
        peaks = []
        for _, i in cand:
            if all(abs(i - p) * hop >= 0.05 for p in peaks):
                peaks.append(i)
            if len(peaks) == kk:
                break
        peaks.sort()
        if len(peaks) < kk:                      # vowels the sound can't separate: where the letters say they are
            peaks = []
            pos = 0
            for part in parts:
                i0_, i1_ = nucleus(part)
                c0, c1 = got[pos + i0_][1], got[pos + max(i0_, i1_ - 1)][2]
                peaks.append(int(((c0 + c1) / 2 - a) / hop))
                pos += len(part)
            peaks = [int(np.clip(p, 0, len(seg) - 1)) for p in peaks]
        vow = []
        for p in peaks:
            thr = seg[p] - 10.0
            v0 = p
            while v0 > 0 and seg[v0 - 1] > thr and vw[v0 - 1]:
                v0 -= 1
            v1 = p + 1
            while v1 < len(seg) and seg[v1] > thr and vw[v1]:
                v1 += 1
            if v1 - v0 < 8:                      # at least 40 ms of vowel to hold
                v0, v1 = max(0, p - 4), min(len(seg), p + 4)
            vow.append([v0, v1])
        for q in range(kk - 1):
            if vow[q][1] > vow[q + 1][0]:
                m = (peaks[q] + peaks[q + 1]) // 2
                vow[q][1], vow[q + 1][0] = min(vow[q][1], m), max(vow[q + 1][0], m)
        bounds = [0]
        for q in range(1, kk):
            cd, _ = coda_onset(parts[q - 1])
            _, on = coda_onset(parts[q])
            share = cd / (cd + on) if cd + on else 0.5
            bounds.append(int(round(vow[q - 1][1] + share * (vow[q][0] - vow[q - 1][1]))))
        bounds.append(len(seg))
        for q in range(kk):
            out.append([(j0 + bounds[q]) * hop, (j0 + vow[q][0]) * hop, (j0 + vow[q][1]) * hop, (j0 + bounds[q + 1]) * hop, parts[q]])
    return out


# ------------------------------------------------------------------ WSOLA: any time map, pitch kept
def wsola(x, map_t, map_s, n_out, N=1024, tol=320):
    """Read x along a time map (output sample -> input sample, piecewise linear through (map_t, map_s)),
    laying 50%-overlapped Hann frames, each nudged within +-tol samples to line up with the waveform the
    previous frame would have continued into."""
    H = N // 2
    w = np.hanning(N + 1)[:N]
    pad = N + tol + 2
    xp = np.concatenate([np.zeros(pad), x, np.zeros(pad + N)])
    out = np.zeros(n_out + N)
    ws = np.zeros(n_out + N)
    prev = None
    for k in range(-H, n_out, H):
        c = k + H                                   # the frame's centre in the output
        s = int(np.interp(c, map_t, map_s)) - H     # where its start should come from
        s = int(np.clip(s, -pad + tol, len(x) + N))
        if prev is not None:
            nat = prev + H
            ref = xp[pad + nat:pad + nat + N]
            seg = xp[pad + s - tol:pad + s + tol + N]
            if len(seg) >= N + 2 * tol and np.abs(ref).max() > 1e-5:
                cc = np.correlate(seg, ref, 'valid')
                s = s - tol + int(np.argmax(cc))
        fr = xp[pad + s:pad + s + N] * w
        o0 = k
        lo = max(0, -o0)
        out[o0 + lo:o0 + N] += fr[lo:]
        ws[o0 + lo:o0 + N] += w[lo:]
        prev = s
    return out[:n_out] / np.maximum(ws[:n_out], 0.5)


# ------------------------------------------------------------------ the melody
def midi_of(p):
    return float(p) if isinstance(p, (int, float, np.integer, np.floating)) else float(gb.note(p))


def plan(syls, notes, beat_s, max_onset=0.11, max_coda=0.12, gap=0.03):
    """Where each syllable goes on the melody. notes: one per syllable, (beat, beats, pitch) or a tuple of
    them (a melisma). Returns, per syllable, target times (A, V0, V1, B) in seconds from the line's first
    beat, and its pitch segments [(t0, t1, midi)]."""
    if len(notes) != len(syls):
        raise ValueError(f'{len(syls)} syllables but {len(notes)} notes: '
                         f'{[s[4] for s in syls]}')
    ns = [n if isinstance(n[0], tuple) else (n,) for n in notes]
    out = []
    for i, (syl, nn) in enumerate(zip(syls, ns)):
        a, v0, v1, b, _ = syl
        T = nn[0][0] * beat_s
        E = (nn[-1][0] + nn[-1][1]) * beat_s
        onset = min(v0 - a, max_onset)
        coda = min(b - v1, max_coda)
        nxt = ns[i + 1][0][0] * beat_s if i + 1 < len(ns) else None
        if nxt is not None:
            n_on = min(syls[i + 1][1] - syls[i + 1][0], max_onset)
            touching = abs(nxt - E) < 1e-6
            end = nxt - n_on if touching else min(E, nxt - n_on) - gap
        else:
            end = E - gap
        end = max(end, T + 0.06)
        V1 = max(T + 0.04, end - coda)
        pitches = [(n[0] * beat_s, (n[0] + n[1]) * beat_s, midi_of(n[2])) for n in nn]
        out.append(dict(A=T - onset, V0=T, V1=V1, B=V1 + coda, src=(a, v0, v1, b), pitches=pitches, syl=syl[4]))
    return out


def pitch_curve(pl, glide=0.06, vib_depth=0.22, vib_hz=5.4, vib_after=0.28):
    """Target MIDI as a function of time (seconds from the first beat): each note held, a glide into it
    from the note before when they touch, vibrato fading in on long notes"""
    segs = []
    for p in pl:
        for j, (t0, t1, m) in enumerate(p['pitches']):
            lo = p['A'] if j == 0 else t0
            hi = p['B'] if j == len(p['pitches']) - 1 else t1
            segs.append((lo, hi, t0, t1, m))
    segs.sort()

    def at(t):
        for k, (lo, hi, t0, t1, m) in enumerate(segs):
            if lo <= t < hi:
                v = m
                if k and t >= t0 and segs[k - 1][1] >= lo - 0.02 and t - t0 < glide:   # glide in from the last note
                    pm = segs[k - 1][4]
                    u = (t - t0) / glide
                    v = pm + (m - pm) * (3 * u * u - 2 * u ** 3)
                held = t - t0
                if t1 - t0 > 0.42 and held > vib_after:
                    v += vib_depth * min(1.0, (held - vib_after) / 0.25) * np.sin(2 * np.pi * vib_hz * (held - vib_after))
                return v
        return None
    return at


def resynth(w, f0_hz, n_fft=1024, hop=256, lift=0.0022, top=8500.0, hold=None):
    """Sing w at the pitch f0_hz (Hz per sample, 0 where nothing is sung): every frame's spectral envelope
    (the cepstrum, smoothed so only the shape of the mouth is left, not the old pitch) played by a harmonic
    series at the new pitch. The original sound is kept where it is not a vowel (the low band is not
    stronger than the hiss band: s, t, sh, f) and between notes, so the consonants stay as they were said.
    Works on rough, gravelly voices, where pitch-synchronous methods find no pitch to move."""
    n = len(w)
    win = np.hanning(n_fft)
    F = 1 + max(0, (n - n_fft) // hop)
    wp = np.pad(w, (0, n_fft + hop))
    idx = np.arange(n_fft)[None, :] + hop * np.arange(F)[:, None]
    X = np.fft.rfft(wp[idx] * win, axis=1)
    mag = np.abs(X) + 1e-9
    cep = np.fft.irfft(np.log(mag), axis=1)
    L = int(lift * SR)
    cep[:, L:n_fft - L] = 0.0
    env = np.exp(np.fft.rfft(cep, axis=1).real) / (win.sum() / 2)    # a sine of amplitude A peaks at A * sum(win) / 2
    freqs = np.fft.rfftfreq(n_fft, 1 / SR)
    lowE = (mag[:, (freqs >= 120) & (freqs < 1000)] ** 2).sum(1)
    hiE = (mag[:, (freqs >= 2500) & (freqs < 8000)] ** 2).sum(1)
    ratio = 10 * np.log10(lowE / (hiE + 1e-12) + 1e-12)
    loud = 10 * np.log10(lowE + hiE + 1e-12)
    v = np.clip((ratio - 2.0) / 8.0, 0, 1) * np.clip((loud - (loud.max() - 45)) / 10.0, 0, 1)
    centers = hop * np.arange(F) + n_fft / 2
    f0 = np.nan_to_num(np.asarray(f0_hz, float))
    on = f0 > 1
    vs = np.interp(np.arange(n), centers, v)
    if hold is not None:                         # a held vowel is always sung, however breathy the take was
        vs = np.maximum(vs, np.clip(gb.onepole_lp(hold.astype(float), 60) * 1.05, 0, 1))
    vs = vs * gb.onepole_lp(on.astype(float), 40)
    phase = 2 * np.pi * np.cumsum(f0) / SR
    f0c = np.interp(centers, np.arange(n), f0)
    out = np.zeros(n)
    if on.any():
        K = int(top / max(60.0, f0[on].min()))
        rows = np.arange(F)
        binw = SR / n_fft
        for k in range(1, K + 1):
            fk = k * f0c
            pos = np.clip(fk / binw, 0, env.shape[1] - 2)
            i0 = pos.astype(int)
            fr = pos - i0
            amp = env[rows, i0] * (1 - fr) + env[rows, i0 + 1] * fr
            amp[(fk > top) | (fk < 1)] = 0.0
            out += np.interp(np.arange(n), centers, amp) * np.sin(k * phase)
    # loudness: the rebuilt vowels as loud as the said ones (both smoothed the same way, so the gain never
    # lags behind a sudden start), within +-12 dB of what the envelope gave
    k = np.hanning(1323)
    k /= k.sum()
    ew = np.sqrt(np.convolve(w ** 2, k, 'same') + 1e-10)
    eo = np.sqrt(np.convolve(out ** 2, k, 'same') + 1e-10)
    out = out * np.clip(ew / eo, 0.25, 4.0)
    return vs * out + (1 - vs) * w


def guide(x, syls, notes, beat_s, lead=0.25, tune=True, tail=0.35, vib_depth=0.22, glide=0.06, how='resynth', **kw):
    """The take x (mono, 44.1k), its syllable times (syllable_times), the notes (one per syllable) ->
    (audio, lead): the line sung on the melody, starting `lead` seconds before its first beat.
    how: 'resynth' (the vowels rebuilt at the pitch: works on any voice) or 'psola' (the voice itself moved)"""
    pl = plan(syls, notes, beat_s, **kw)
    lead = max(lead, -min(p['A'] for p in pl) + 0.02)
    mt, ms_ = [], []
    for p in pl:
        a, v0, v1, b = p['src']
        for T, S in ((p['A'], a), (p['V0'], v0), (p['V1'], v1), (p['B'], b)):
            T, S = (T + lead) * SR, S * SR
            if mt and T <= mt[-1]:
                T = mt[-1] + 1
            if ms_ and S < ms_[-1]:
                S = ms_[-1]
            mt.append(T)
            ms_.append(S)
    n_out = int((pl[-1]['B'] + lead + tail) * SR)
    mt = np.array([0.0] + mt + [n_out + SR])
    ms_ = np.array([max(0.0, ms_[0] - mt[1])] + ms_ + [ms_[-1] + n_out + SR - mt[-1]])
    y = wsola(x, mt, ms_, n_out)
    # silence the rests: open around each syllable, closed between them
    gate = np.zeros(n_out)
    for p in pl:
        i0, i1 = int((p['A'] + lead - 0.012) * SR), int((p['B'] + lead + 0.03) * SR)
        gate[max(0, i0):min(n_out, i1)] = 1.0
    gate = np.clip(gb.onepole_lp(gate, 60) * 1.02, 0, 1)
    y = y * gate
    if tune:
        curve = pitch_curve(pl, glide=glide, vib_depth=vib_depth)
        if how == 'resynth':
            tt = np.arange(0, n_out, 64)
            mm = np.array([curve(i / SR - lead) if curve(i / SR - lead) is not None else np.nan for i in tt])
            hz_ = np.where(np.isnan(mm), 0.0, gb.hz(np.nan_to_num(mm, nan=60.0)))
            f0 = np.interp(np.arange(n_out), tt, hz_)
            f0[np.interp(np.arange(n_out), tt, np.isnan(mm).astype(float)) > 0.5] = 0.0
            hold = np.zeros(n_out, bool)
            for p in pl:
                hold[int((p['V0'] + lead) * SR):int((p['V1'] + lead) * SR)] = True
            y = resynth(y, f0, hold=hold) * gate
        else:
            f0, hop = vox.f0_track(y)

            def target(t, fa):
                m = curve(t - lead)
                return None if m is None else float(gb.hz(m))
            y = vox.psola(y, target, hop, f0) * gate
    return y, lead, pl


# ------------------------------------------------------------------ helpers for checking a guide
def pitch_error(y, pl, lead):
    """Median absolute error in cents between the sung pitch and the notes, over the held part of each note"""
    f, hop = vox.f0_track(y)
    t = np.arange(len(f)) * hop + 1024 / 22050
    errs = []
    for p in pl:
        for t0, t1, m in p['pitches']:
            sel = (t >= t0 + lead + 0.07) & (t < t1 + lead - 0.03) & ~np.isnan(f)
            if sel.any():
                errs += list(100 * (vt.midi(f[sel]) - m))
    e = np.abs(np.array(errs)) if errs else np.array([np.nan])
    return float(np.median(e)), float(np.percentile(e, 90)), len(errs)

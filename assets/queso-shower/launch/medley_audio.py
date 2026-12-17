"""Cut "Never Looked Better in 30 seconds": every song's hook, in album order, hard cut on the downbeat.

Each window starts on a bar line where her line starts and ends between phrases (checked against the
vocal stems), so no word is cut off. The windows come from the arrangements in
../../never-looked-better/src/songs.py and bite.py.

Writes <out>/medley.wav (24-bit) and <out>/medley.json: each segment's reel time, tempo and hook, and
per-frame kick and level envelopes for the visuals.

usage: python3 medley_audio.py <release dir with the seven mastered WAVs> <out dir>
"""
import json, os, subprocess, sys

import numpy as np

from reel_audio import SR, FPS, band, envelope

XF = 0.008                         # crossfade at each cut

# file, BPM, first bar, bars, pre-roll (s), song start in the file (s), the line, the style
SEGMENTS = [
    ('01 Out of Office', 126, 64, 2, 0.0, 0.0, 'Out of office… out of my mind.', 'tech house · 126 BPM'),
    ('02 Golden Hour', 105, 24, 2, 0.0, 0.0, 'Meet me at golden hour.', 'moombahton · 105 BPM'),
    ('03 Plus One', 132, 8, 2, 0.0, 0.0, 'Plus one. Plus one. You’re my plus one.', 'UK garage · 132 BPM'),
    ("04 Can't Hear You", 174, 26, 3, 0.0, 0.0, 'I can’t hear you… but I feel you.', 'drum & bass · 174 BPM'),
    ('05 Bite Size', 140, 46, 3, 0.12, 0.05, 'Love never looked better… with—', 'dubstep · 140 BPM'),
    ("06 Don't Let It End", 130, 38, 2, 0.0, 0.0, 'Don’t let it end.', 'acid techno · 130 BPM'),
    ('07 Say It Back', 140, 16, 3, 0.0, 0.0, 'Say it back… say it back.', '2-step · 140 BPM'),
]


def read(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).T.astype(np.float64)


def main(release, out):
    os.makedirs(out, exist_ok=True)
    n = int(XF * SR)
    fade = np.linspace(0, 1, n)
    mix, segs, t = None, [], 0.0
    for i, (name, bpm, bar0, bars, pre, offset, line, style) in enumerate(SEGMENTS):
        y = read(os.path.join(release, name + '.wav'))
        bar = 240 / bpm
        a = int(round((offset + bar0 * bar - pre) * SR))
        b = int(round((offset + (bar0 + bars) * bar) * SR)) + (n if i < len(SEGMENTS) - 1 else 0)
        x = y[:, a:b].copy()
        if mix is None:
            mix = x
        else:                                   # a short linear crossfade, the new song's downbeat on the cut
            mix = np.concatenate([mix[:, :-n], mix[:, -n:] * fade[::-1] + x[:, :n] * fade, x[:, n:]], axis=1)
        dur = pre + bars * bar
        segs.append(dict(i=i + 1, name=name[3:], bpm=bpm, start=round(t, 3), downbeat=round(t + pre, 3),
                         end=round(t + dur, 3), beat=60 / bpm, line=line, style=style))
        t += dur
    k = int(0.004 * SR)
    mix[:, :k] *= np.linspace(0, 1, k)
    mix[:, -int(0.02 * SR):] *= np.linspace(1, 0, int(0.02 * SR))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-',
                    '-af', 'alimiter=limit=0.87:attack=1:release=60:level=false:latency=1',   # -1.2 dB, for the odd peak
                    '-c:a', 'pcm_s24le', os.path.join(out, 'medley.wav')],
                   input=mix.T.astype(np.float32).tobytes(), check=True)
    mono = mix.mean(0)
    kick = envelope(band(mono, 'lowpass=f=120,lowpass=f=120'), release=0.12)
    level = envelope(mono, attack=0.02, release=0.3)
    # Bite Size's drop lands two bars after its downbeat
    bite = segs[4]
    data = dict(fps=FPS, duration=round(mix.shape[1] / SR, 3), segments=segs,
                bite_drop=round(bite['downbeat'] + 2 * 240 / 140, 3),
                kick=[round(v, 3) for v in kick], level=[round(v, 3) for v in level])
    with open(os.path.join(out, 'medley.json'), 'w') as fh:
        json.dump(data, fh)
    print(f"medley.wav {data['duration']} s")
    for s in segs:
        print(f"  {s['start']:6.2f}  {s['name']}")


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])

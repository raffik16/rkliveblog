"""Cut the launch reel's audio from the Bite Size master and measure it for the visuals.

The edit, on Bite Size's own bar grid (140 BPM, 16-beat blocks, the song starts 50 ms into the file):
  0.00 s  break: "Falling in love on the weekend."          block 8, beats 4-12
  3.58 s  hard cut on the bar line into build 2: the "Lo-" stutter, "love never looked better... with-"
  8.72 s  drop 2 finishes the line                           block 12
 13.86 s  the last bar of the phrase: the end card comes up, and stays up for one more bar
 17.29 s  end, on the next downbeat, so the reel loops on a bar line

Writes <out>/reel.wav (24-bit) and <out>/reel.json: the section times, every word's time (from the
speech-to-text timings of the takes) and, per video frame, the kick, snare and level envelopes.

usage: python3 reel_audio.py "<release>/05 Bite Size.wav" <vocals dir> <out dir>
"""
import json, os, subprocess, sys

import numpy as np

SR = 44100
FPS = 30
BEAT = 60 / 140
BLOCK = 16 * BEAT
OFFSET = 0.05                      # song time 0 is 50 ms into the file
PRE = 0.15                         # pre-roll, so the first syllable isn't clipped
XF = 0.012                         # crossfade at the cut


def at(block, beat):
    return block * BLOCK + beat * BEAT


A0, A1 = at(8, 4) - PRE, at(8, 12)            # song times of segment A
B0, B1 = at(11, 4), at(13, 4)                 # and segment B: five bars of drop, the last under the end card
CUT = A1 - A0                                 # reel time of the cut
END = CUT + (B1 - B0)


def reel_time(song_t):
    """Reel time of a moment in the song, or None if the edit leaves it out."""
    if A0 <= song_t < A1:
        return song_t - A0
    if B0 <= song_t <= B1:
        return CUT + song_t - B0
    return None


def read(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).T.astype(np.float64)


def band(x, af):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-',
                          '-af', af, '-f', 'f32le', '-'], input=x.astype(np.float32).tobytes(),
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def envelope(x, attack=0.004, release=0.14):
    """Per-frame envelope in 0..1: fast attack, slow release, normalised to the loudest frame."""
    h = SR // FPS
    n = len(x) // h
    e = np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1))
    out, v = np.zeros(n), 0.0
    ka, kr = np.exp(-1 / (attack * FPS)), np.exp(-1 / (release * FPS))
    for i, s in enumerate(e):
        v = s + (v - s) * (ka if s > v else kr)
        out[i] = v
    return out / (out.max() + 1e-12)


def words():
    """Every word the reel shows, at its reel time. Placement follows bite.py: a clip of a take is placed at
    a song time minus its lead, so word time = place time - lead + (word start - clip start)."""
    def load(name):
        with open(os.path.join(VOCALS, name)) as fh:
            return [w for w in json.load(fh)['words'] if w['type'] == 'word']
    take, looked = load('her_05_bite_size.timing.json'), load('her_05_bite_size_looked.timing.json')
    out = []

    def place(ws, clip0, clip1, song_t, lead):
        for w in ws:
            if clip0 <= w['start'] < clip1:
                t = reel_time(song_t - lead + w['start'] - clip0)
                if t is not None:
                    out.append(dict(text=w['text'].strip(), t=round(t, 3),
                                    end=round(t + w['end'] - w['start'], 3)))
    place(take, 9.34, 11.95, at(8, 4), 0.08)          # "Falling in love on the weekend."
    place(looked, 3.22, 4.90, at(11, 8), 0.10)        # "Love never looked better"
    place(take, 5.62, 5.97, at(11, 12.5), 0.08)       # "with-", cut before "you"
    return out


def main(master, out):
    os.makedirs(out, exist_ok=True)
    y = read(master)
    i = lambda song_t: int(round((song_t + OFFSET) * SR))
    a = y[:, i(A0):i(A1) + int(XF * SR)]
    b = y[:, i(B0):i(B1)]
    n = int(XF * SR)
    fade = np.sin(np.linspace(0, np.pi / 2, n))       # equal-power crossfade at the cut
    mix = np.concatenate([a[:, :-n], a[:, -n:] * fade[::-1] + b[:, :n] * fade, b[:, n:]], axis=1)
    k = int(0.004 * SR)
    mix[:, :k] *= np.linspace(0, 1, k)                # no click at either end
    mix[:, -k:] *= np.linspace(1, 0, k)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-',
                    '-c:a', 'pcm_s24le', os.path.join(out, 'reel.wav')],
                   input=mix.T.astype(np.float32).tobytes(), check=True)

    mono = mix.mean(0)
    kick = envelope(band(mono, 'lowpass=f=120,lowpass=f=120'), release=0.12)
    snare = envelope(band(mono, 'highpass=f=1800,highpass=f=1800'), release=0.09)
    level = envelope(mono, attack=0.02, release=0.3)
    beat = lambda block, b: reel_time(at(block, b))
    data = dict(
        fps=FPS, duration=round(mix.shape[1] / SR, 3), beat=BEAT,
        sections=dict(cut=round(CUT, 3), stutter=round(beat(11, 6), 3), hook=round(beat(11, 8), 3),
                      with_=round(beat(11, 12.5), 3), drop=round(beat(12, 0), 3), end=round(END, 3)),
        stutter=[round(beat(11, 6 + k / 4), 3) for k in range(4)] + [round(beat(11, 7 + k / 8), 3) for k in range(8)],
        words=words(),
        kick=[round(v, 3) for v in kick], snare=[round(v, 3) for v in snare], level=[round(v, 3) for v in level],
    )
    with open(os.path.join(out, 'reel.json'), 'w') as fh:
        json.dump(data, fh)
    print(f"reel.wav {data['duration']} s; cut {data['sections']['cut']} s, drop {data['sections']['drop']} s")
    print(' '.join(f"{w['text']}@{w['t']}" for w in data['words']))


if __name__ == '__main__':
    VOCALS = sys.argv[2]
    main(sys.argv[1], sys.argv[3])

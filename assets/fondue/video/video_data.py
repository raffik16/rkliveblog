"""A song's video data: its timeline and its beat.

usage: python3 -I video_data.py "<render dir>/Life Is a Fondue.wav" <data dir> fondue

Reads the cues songs.py writes beside every render (sections; every line with its words, and every sung line
with its syllables, in song seconds; who sings it; the crowd's shouts; the fondue sounds) and writes <data dir>/<name>.json: those cues, the tempo,
and the kick, snare and level per video frame, so every move lands on the music. Copies the audio beside it
as <name>.wav for the mux.
"""
import json
import os
import shutil
import subprocess
import sys

import numpy as np

SR, FPS = 48000, 30


def read(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def band(x, af):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', af,
                          '-f', 'f32le', '-'], input=x.astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def envelope(x, attack=0.004, release=0.14):
    """Per-frame envelope in 0..1: fast attack, slow release, normalised to the loudest frame"""
    h = SR // FPS
    n = len(x) // h
    e = np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1))
    out, v = np.zeros(n), 0.0
    ka, kr = np.exp(-1 / (attack * FPS)), np.exp(-1 / (release * FPS))
    for i, s in enumerate(e):
        v = s + (v - s) * (ka if s > v else kr)
        out[i] = v
    return out / (out.max() + 1e-12)


def main(wav, out, name):
    os.makedirs(out, exist_ok=True)
    cues = json.load(open(wav[:-4] + '.cues.json'))
    x = read(wav)
    kick = envelope(band(x, 'lowpass=f=110,lowpass=f=110'), release=0.12)
    snare = envelope(band(x, 'highpass=f=1800,highpass=f=1800'), release=0.09)
    level = envelope(x, attack=0.02, release=0.3)
    data = dict(title=cues['title'], fps=FPS, duration=round(len(x) / SR, 3), beat=cues['beat'], bpm=cues['bpm'], bpb=cues['bpb'],
                cues=cues['cues'], kick=[round(v, 3) for v in kick], snare=[round(v, 3) for v in snare],
                level=[round(v, 3) for v in level])
    json.dump(data, open(os.path.join(out, name + '.json'), 'w'), ensure_ascii=False)
    shutil.copyfile(wav, os.path.join(out, name + '.wav'))
    print(f"{data['duration']} s, {len(data['cues'])} cues, {len(kick)} frames of envelope")


if __name__ == '__main__':
    main(*sys.argv[1:4])

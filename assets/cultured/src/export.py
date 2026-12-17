"""Cultured's release files: tagged 320 kbps MP3s from the rendered masters, each turned down if its decoded
MP3 would pass -1 dBTP (an MP3 can peak higher than the WAV it was made from).

usage: python3 -I export.py <render dir> <out dir>
"""
import os
import re
import subprocess
import sys

GENRE = {1: 'Folk', 2: 'Chanson', 3: 'Funk', 4: 'Italo Disco', 5: 'New Wave'}


def true_peak(path):
    r = subprocess.run(['ffmpeg', '-v', 'info', '-i', path, '-af', 'ebur128=peak=true:framelog=quiet', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr.split('Summary')[-1]
    I = float(re.search(r'I:\s+(-?[\d.]+)', r).group(1))
    tp = float(re.search(r'Peak:\s+(-?[\d.]+)', r).group(1))
    return I, tp


def encode(wav, mp3, n, title, gain_db=0.0):
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', wav, '-af', f'volume={gain_db}dB', '-c:a', 'libmp3lame', '-b:a', '320k',
           '-id3v2_version', '3', '-metadata', f'title={title}', '-metadata', 'artist=Queso Shower',
           '-metadata', 'album_artist=Queso Shower', '-metadata', 'album=Cultured', '-metadata', f'track={n}/5',
           '-metadata', f'genre={GENRE[n]}', '-metadata', 'date=2026', mp3]
    subprocess.run(cmd, check=True)


def main(src, out):
    os.makedirs(out, exist_ok=True)
    for f in sorted(os.listdir(src)):
        if not re.match(r'^\d\d .*\.wav$', f):
            continue
        n = int(f[:2])
        title = f[3:-4]
        mp3 = os.path.join(out, f[:-4] + '.mp3')
        gain = 0.0
        for _ in range(4):
            encode(os.path.join(src, f), mp3, n, title, gain)
            I, tp = true_peak(mp3)
            if tp <= -1.0:
                break
            gain -= tp + 1.0 + 0.05
        print(f'{f[:-4]:38} {I:6.1f} LUFS  {tp:5.1f} dBTP  (gain {gain:+.2f} dB)')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])

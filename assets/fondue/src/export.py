"""The single's release file: a tagged 320 kbps MP3 from the rendered master, turned down if the decoded MP3
would pass -1 dBTP (an MP3 can peak higher than the WAV it was made from).

usage: python3 -I export.py <render dir> <out dir>
"""
import os
import re
import subprocess
import sys

TITLE = 'Life Is a Fondue'


def true_peak(path):
    r = subprocess.run(['ffmpeg', '-v', 'info', '-i', path, '-af', 'ebur128=peak=true:framelog=quiet', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr.split('Summary')[-1]
    I = float(re.search(r'I:\s+(-?[\d.]+)', r).group(1))
    tp = float(re.search(r'Peak:\s+(-?[\d.]+)', r).group(1))
    return I, tp


def encode(wav, mp3, gain_db=0.0):
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', wav, '-af', f'volume={gain_db}dB', '-c:a', 'libmp3lame', '-b:a', '320k',
           '-id3v2_version', '3', '-metadata', f'title={TITLE}', '-metadata', 'artist=Queso Shower',
           '-metadata', 'album_artist=Queso Shower', '-metadata', f'album={TITLE} - Single', '-metadata', 'track=1/1',
           '-metadata', 'genre=Hip-Hop', '-metadata', 'date=2026', mp3]
    subprocess.run(cmd, check=True)


def main(src, out):
    os.makedirs(out, exist_ok=True)
    for f in [TITLE + '.wav']:
        mp3 = os.path.join(out, f[:-4] + '.mp3')
        gain = 0.0
        for _ in range(4):
            encode(os.path.join(src, f), mp3, gain)
            I, tp = true_peak(mp3)
            if tp <= -1.0:
                break
            gain -= tp + 1.0 + 0.05
        print(f'{f[:-4]:38} {I:6.1f} LUFS  {tp:5.1f} dBTP  (gain {gain:+.2f} dB)')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])

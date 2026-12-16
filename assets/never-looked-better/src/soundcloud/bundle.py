"""Build the SoundCloud upload bundle for Never Looked Better.

Reads the 24-bit release WAVs that export.py writes and the PNGs that
render.cjs renders from art.html. Writes SoundCloud-ready JPGs (square art at
3000 px, all under 2 MB) and lossless, tagged FLACs with the track art
embedded. Every FLAC is checked: 24-bit, and the decoded audio is
bit-identical to the WAV it came from. UPLOAD.md is the guide that goes with it.

usage: node render.cjs <png_dir>
       python3 bundle.py <release_dir> <png_dir> <bundle_dir>
"""
import hashlib, json, os, subprocess, sys

ARTIST = 'Queso Shower'
ALBUM = 'Never Looked Better'
YEAR = '2026'
ATTRIB = 'vocals: elevenlabs.io'   # ElevenLabs free plan: attribution in the title
COMMENT = ('Every voice is AI-generated with ElevenLabs (elevenlabs.io), free plan: '
           'non-commercial use only. Beats, synths and mix are programmed in code.')

# (EP track, source file number in release/, title, genre)
TRACKS = [
    (1, '01', 'Out of Office', 'Tech House'),
    (2, '02', 'Golden Hour', 'Moombahton'),
    (3, '03', 'Plus One', 'UK Garage'),
    (4, '04', "Can't Hear You", 'Drum & Bass'),
    (5, '05', 'Bite Size', 'Dubstep'),
    (6, '06', "Don't Let It End", 'Acid Techno'),
    (7, '07', 'Say It Back', '2-Step'),
]


def pcm_md5(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-map', '0:a', '-f', 's24le', '-'],
                         capture_output=True, check=True).stdout
    return hashlib.md5(raw).hexdigest(), len(raw)


def probe(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries',
                          'stream=codec_name,sample_rate,channels,bits_per_raw_sample:format=duration',
                          '-of', 'json', path], capture_output=True, check=True, text=True).stdout
    j = json.loads(out)
    return {**j['streams'][0], 'duration': float(j['format']['duration'])}


def jpg(png, out, width=None, max_bytes=2_000_000):
    vf = ['-vf', f'scale={width}:-1:flags=lanczos'] if width else []
    for q in (2, 3, 4, 6, 8):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', png, *vf, '-q:v', str(q), out], check=True)
        if os.path.getsize(out) < max_bytes:
            return
    raise SystemExit(f'{out} is over {max_bytes} bytes')


def artwork(pngs, art):
    os.makedirs(art, exist_ok=True)
    jpg(os.path.join(pngs, 'cover.png'), os.path.join(art, 'Cover.jpg'))
    jpg(os.path.join(pngs, 'header.png'), os.path.join(art, 'Profile header.jpg'), 2480)
    jpg(os.path.join(pngs, 'avatar.png'), os.path.join(art, 'Profile picture.jpg'), 1000)
    for n, _, title, _ in TRACKS:
        jpg(os.path.join(pngs, f'track-{n:02d}.png'), os.path.join(art, f'Track {n:02d} {title}.jpg'))


def main(release, pngs, bundle):
    audio = os.path.join(bundle, 'Audio')
    art = os.path.join(bundle, 'Artwork')
    os.makedirs(audio, exist_ok=True)
    artwork(pngs, art)
    total = 0.0
    for n, src, title, genre in TRACKS:
        wav = os.path.join(release, f'{src} {title}.wav')
        cover = os.path.join(art, f'Track {n:02d} {title}.jpg')
        flac = os.path.join(audio, f'{n:02d} {title}.flac')
        tags = {
            'title': f'{title} ({ATTRIB})', 'artist': ARTIST, 'album_artist': ARTIST,
            'album': ALBUM, 'track': f'{n}/{len(TRACKS)}', 'date': YEAR, 'genre': genre,
            'comment': COMMENT,
        }
        cmd = ['ffmpeg', '-v', 'error', '-y', '-i', wav, '-i', cover, '-map', '0:a', '-map', '1:v',
               '-c:a', 'flac', '-compression_level', '8', '-c:v', 'copy',
               '-disposition:v', 'attached_pic', '-metadata:s:v', 'comment=Cover (front)']
        for k, v in tags.items():
            cmd += ['-metadata', f'{k}={v}']
        subprocess.run(cmd + [flac], check=True)

        a, b = probe(wav), probe(flac)
        assert b['codec_name'] == 'flac' and b['bits_per_raw_sample'] == '24', b
        assert b['sample_rate'] == a['sample_rate'] and b['channels'] == a['channels'], (a, b)
        assert pcm_md5(wav) == pcm_md5(flac), f'{flac}: audio differs from {wav}'
        total += b['duration']
        m, s = divmod(b['duration'], 60)
        print(f'{os.path.basename(flac):26s} {int(m)}:{s:04.1f}  {os.path.getsize(flac)/1e6:5.1f} MB  '
              f'{b["sample_rate"]} Hz 24-bit  bit-identical to WAV')
    m, s = divmod(total, 60)
    print(f'total {int(m)}:{s:04.1f}')


if __name__ == '__main__':
    main(*sys.argv[1:4])

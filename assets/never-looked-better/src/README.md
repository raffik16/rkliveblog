# Never Looked Better: source

Scripts that turn the one-take vocals in `../vocals` into the hook demos, the hook reel and the six full songs. Beats, synths, drums, effects, mixing and mastering are all done in code here; ElevenLabs only supplied the voices.

```sh
python3 -I demos.py            # all nine hook demos (or: demos.py 1 4 10)
python3 -I reel.py bite.mp3    # the hook reel, in album order; the Bite Size excerpt is optional
python3 -I songs.py            # the six full songs, mixed and mastered (or: songs.py 1 7)
node bite/render.cjs "$NLB_SONGS/bite-size.instrumental.wav"   # Bite Size from the /drop engine, offline
python3 -I bite.py             # Bite Size (track 5): her hook, the mix and the master, like the other six
python3 -I export.py           # release files: 24-bit WAV masters, 320k MP3s, premasters, stems
node soundcloud/render.cjs art # artwork PNGs: cover, six track images, profile picture and header
python3 -I soundcloud/bundle.py "$NLB_SONGS/release" art bundle   # SoundCloud bundle: seven tagged FLACs and JPGs
```

Demos go to `$NLB_OUT` and songs to `$NLB_SONGS` (defaults: folders in the system temp folder). Set `NLB_STEMS` to a folder to also get each song's processed buses, which `export.py` groups into five stems. Needs Python 3 with numpy and ffmpeg built with rubberband and soxr.

## The studio chain (songs)

Each song is arranged in `songs.py`, then `lib/studio.py` mixes and masters it the way the genre research in `research/` says releases are made:

- **Sound design per genre**: tuned kicks (sub, knock and click layers), layered claps, real snare bodies, swung hats with velocity, conga and rim percussion; a tech house mid bass over a sine sub, a moombahton glide lead, a UK garage organ bassline with a legato sub, a drum & bass reese with a moving notch, a 303-style acid line with slides, accents and a filter knob that moves over the track, a techno rumble.
- **Mix**: every bus is processed and set to a loudness while it plays (kick, drums, tops, sub, bass, music, vocals, FX, ambience). Low end stays mono. The kick (and the snare, in some songs) sidechains the bass and music, with the release timed to the tempo. The vocal ducks only the 0.9-5 kHz band of the music while she sings. Reverb and dotted-eighth delay returns are filtered and duck under the dry vocal.
- **Master**: high-pass, mono below 100-140 Hz, broad EQ moves toward the genre's tonal balance (at most 2.5 dB), glue compression, a 4x-oversampled soft clipper, then a 4x-oversampled limiter to the loudness target at -1 dBTP.

Targets and results (integrated loudness, peak-to-loudness ratio, low end):

| Song | Genre | BPM | Target | PLR |
|---|---|---|---|---|
| 1 Out of Office | tech house | 126 | -8.0 LUFS | ~7 dB |
| 2 Golden Hour | moombahton | 105 | -8.5 LUFS | ~7.5 dB |
| 3 Plus One | UK garage / bassline | 132 | -8.0 LUFS | ~7 dB |
| 4 Can't Hear You | drum & bass | 174 | -7.8 LUFS | ~6.7 dB |
| 6 Don't Let It End | acid techno | 130 | -7.8 LUFS | ~6.6 dB |
| 7 Say It Back | 2-step | 140 | -9.0 LUFS | ~8 dB |

All masters: true peak -1 dBTP or lower (decoded MP3s too), L/R correlation 1.00 below 60 Hz.

## Files

- `lib/gb.py`: a small groovebox (drums, oversampled synths, filters, reverb, delay, sidechain pump, timeline with swing)
- `lib/studio.py`: the studio kit, the bass and lead line synths, the bus processing, the mixer and the master chain
- `lib/vox.py`: the vocal chain, phone-note filter, pitch shifting, PSOLA auto-tune, doubles
- `lib/vt.py`: reading audio, pitch tracking, timing helpers
- `demos.py`: one function per hook demo, with tempo, key, arrangement and where every vocal line lands
- `reel.py`: joins the demos, evens the loudness and encodes one MP3
- `bite.py`, `bite/`: Bite Size, the song /drop plays live, as track 5. `bite/render.cjs` renders `app/drop/engine` in Chromium's OfflineAudioContext to a float WAV; `bite.py` adds her vocal (the mix sent before, unchanged), ducks the music under it and masters it with the album's chain
- `songs.py`: songs 1, 2, 3, 4, 6 and 7 in 8-bar sections, using only the saved takes, with each song's mix settings
- `export.py`: trims and fades, writes 24-bit WAV masters, tagged 320k MP3s (turned down if the decoded MP3 would pass -1 dBTP), 192k web copies, premasters peaking at -6 dBFS with no limiter, and stems that sum back to the premaster
- `tools/mixreport.py`: loudness, true peak, PLR, band balance against 500 Hz-2 kHz, stereo width and correlation per band, spectral slope
- `tools/remix.py`: rebuilds a mix from its stems with new bus levels and EQ in seconds, so a mix can be tuned without re-rendering
- `tools/clicks.py`, `tools/voxratio.py`: a click scan of the tonal stems, and the lead vocal's loudness against the rest
- `soundcloud/`: the SoundCloud upload bundle. `art.html` is the artwork, `render.cjs` renders it with Playwright, `bundle.py` writes the JPGs and 24-bit FLACs (tagged, art embedded, checked bit-identical to the WAV masters), and `UPLOAD.md` is the step-by-step upload guide with every field to paste
- `research/`: notes from the genre and mix/master research the settings come from

Each demo and song renders the same every time (fixed random seed).

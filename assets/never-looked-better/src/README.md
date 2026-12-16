# Never Looked Better: demo source

Scripts that turn the one-take vocals in `../vocals` into the hook demos and the hook reel. Beats, synths, drums and effects are all generated in code here; ElevenLabs only supplied the voices.

```sh
python3 -I demos.py            # all nine hook demos (or: demos.py 1 4 10)
python3 -I reel.py bite.mp3    # the hook reel, in album order; the Bite Size excerpt is optional
python3 -I songs.py            # the six full songs (or: songs.py 1 7)
python3 -I export.py           # the songs as tagged MP3s, true peak under -0.5 dBFS
```

Demos go to `$NLB_OUT` and songs to `$NLB_SONGS` (defaults: folders in the system temp folder). Needs Python 3 with numpy and ffmpeg built with rubberband and soxr.

- `lib/gb.py`: a small groovebox (drums, oversampled synths, filters, reverb, delay, sidechain pump, master chain)
- `lib/vox.py`: the vocal chain, phone-note filter, pitch shifting, PSOLA auto-tune, doubles
- `lib/vt.py`: reading audio, pitch tracking, timing helpers
- `demos.py`: one function per song, with tempo, key, arrangement and where every vocal line lands
- `reel.py`: joins the demos, evens the loudness and encodes one MP3
- `songs.py`: full radio edits of songs 1, 2, 3, 4, 6 and 7, in 8-bar sections (intro, drops, breakdown, builds, outro), using only the saved takes
- `export.py`: trims, fades, limits at four times the sample rate so peaks between samples are caught, and tags the MP3s

Each demo and song renders the same every time (fixed random seed).

# Never Looked Better: demo source

Scripts that turn the one-take vocals in `../vocals` into the hook demos and the hook reel. Beats, synths, drums and effects are all generated in code here; ElevenLabs only supplied the voices.

```sh
python3 -I demos.py            # all nine demos (or: demos.py 1 4 10)
python3 -I reel.py bite.mp3    # the reel, in album order; the Bite Size excerpt is optional
```

Output goes to `$NLB_OUT` (default: a `never-looked-better` folder in the system temp folder). Needs Python 3 with numpy and ffmpeg built with rubberband and soxr.

- `lib/gb.py`: a small groovebox (drums, oversampled synths, filters, reverb, delay, sidechain pump, master chain)
- `lib/vox.py`: the vocal chain, phone-note filter, pitch shifting, PSOLA auto-tune, doubles
- `lib/vt.py`: reading audio, pitch tracking, timing helpers
- `demos.py`: one function per song, with tempo, key, arrangement and where every vocal line lands
- `reel.py`: joins the demos, evens the loudness and encodes one MP3

Each demo renders the same every time (fixed random seed).

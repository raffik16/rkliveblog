# Queso Shower: Instagram launch

The first three posts: a hello carousel, a 15-second reel of Bite Size and the
album carousel. `POSTS.md` has the order, captions, alt text and settings.

| File | What it does |
|---|---|
| `reel_audio.py` | Cuts the reel's audio from the Bite Size master on the song's bar grid (her break line, a hard cut into build 2, four bars of drop 2) and writes `reel.json`: section times, each word's time and per-frame kick, snare and level envelopes. |
| `reel.html` | The reel, 1080 × 1920, drawn one frame at a time by `frame(t)` from `reel.json`, so every hit lands on the music. |
| `posts.html` | The carousel slides (1080 × 1440), the reel cover and a grid preview. |
| `render.cjs` | Renders it all: JPGs, the grid preview, and the reel's frames muxed with its audio into an H.264/AAC MP4. |

## Build

```sh
# the identity's SVGs and geometry.json (../src/build.py) and the album art PNGs
# (../../never-looked-better/src/soundcloud/render.cjs) come first
python3 reel_audio.py "<release>/05 Bite Size.wav" ../../never-looked-better/vocals reel
node render.cjs <identity build> <album art PNGs> reel "Queso Shower launch"
```

The pages load Unbounded and Inter from Google Fonts, so rendering needs the network.

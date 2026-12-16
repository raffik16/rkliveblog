# Queso Shower: Instagram and TikTok launch

The first three posts on each. Instagram: a hello carousel, a 15-second reel of
Bite Size and the album carousel (`POSTS.md`). TikTok: the Bite Size video in
TikTok's layout, the hello slides as a photo post, and every hook on the album
in 30 seconds (`TIKTOK.md`). Both files have the order, captions and settings.

| File | What it does |
|---|---|
| `reel_audio.py` | Cuts the reel's audio from the Bite Size master on the song's bar grid (her break line, a hard cut into build 2, four bars of drop 2) and writes `reel.json`: section times, each word's time and per-frame kick, snare and level envelopes. |
| `reel.html` | The reel, 1080 × 1920, drawn one frame at a time by `frame(t)` from `reel.json`, so every hit lands on the music. `layout=tiktok` moves the words clear of TikTok's buttons and caption. |
| `medley_audio.py` | Cuts every song's hook, in album order, on its downbeat (windows checked against the vocal stems so no word is cut), and writes `medley.json`. |
| `medley.html` | "Never Looked Better in 30 seconds": each song's art, line and style, a progress bar through the weekend, Bite Size's drop flooding queso, and an end card. |
| `posts.html` | The Instagram slides (1080 × 1440), the reel cover, a grid preview and the TikTok photo slides (1080 × 1920). |
| `render.cjs` | Renders the Instagram set: JPGs, the grid preview, and the reel's frames muxed with its audio into an H.264/AAC MP4. |
| `tiktok.cjs` | Renders the TikTok set the same way. |
| `mux.cjs` | Muxes frames and audio into the MP4s, measuring the decoded true peak and re-encoding with just enough headroom that AAC never takes it over -1 dBTP. |

## Build

```sh
# the identity's SVGs and geometry.json (../src/build.py) and the album art PNGs
# (../../never-looked-better/src/soundcloud/render.cjs) come first
python3 reel_audio.py "<release>/05 Bite Size.wav" ../../never-looked-better/vocals reel
node render.cjs <identity build> <album art PNGs> reel "Queso Shower launch"
python3 medley_audio.py <release> medley
node tiktok.cjs <identity build> <album art PNGs> reel medley "Queso Shower TikTok launch"
```

The pages load Unbounded and Inter from Google Fonts, so rendering needs the network.

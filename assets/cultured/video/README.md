# Burrata (Pull Me Apart): the TikTok video

A 2:23 vertical animation (1080 × 1920, 30 fps) that teaches how burrata is made while the song plays, and
a 24-second loop of its hook. Italo disco on screen too: a striped sun, a neon grid floor rolling on the
beat, lasers and a mirror ball on the choruses. Marco is a mozzarella with a moustache and a chef's hat; she
is a burrata in a skirt of asphodel leaves. Their mouths open on every syllable they sing. Posting notes:
[POSTING.md](POSTING.md).

Everything is drawn in code, one frame at a time, from the song's own timeline: `songs.py` records every
section, every word (where forced alignment found it, moved to where the take was placed) and every sung
syllable (from the melody, which the singing follows exactly). So the lyrics, the mouths and the steps land
on the music.

| Time | Section | On screen |
|---|---|---|
| 0:00 | Intro | The cover: *THIS CHEESE HAS 48 HRS TO LIVE*, a burrata torn open |
| 0:02 | | Italy, a pin on Andria (*From Andria, in Puglia*), leftovers falling into a bowl, the two of them |
| 0:16 | Verse 1 (Marco) | Step 1, 95°F (a copper pot, a thermometer, the culture); step 2, rennet (a dropper, the milk setting, a clock spinning); step 3, a gallon jug to a pound of curd on a scale; step 4, the pH meter falling to 5.2 |
| 0:32 | Pre-chorus (her) | The stretching window on the meter: too early it tears, too late it breaks, 5.2 lands in the green ✓ |
| 0:40 | Chorus (both) | Step 5: the two of them stretching the curd over 185°F water; step 6, a glossy pouch; step 7, rags and cream poured in |
| 0:56 | Verse 2 (her) | Strands torn by hand, soaked in cream, spooned in; step 8, pinched shut and she appears |
| 1:12 | Pre-chorus 2 | The window again |
| 1:20 | Chorus 2 | The recap: the eight steps, one card a bar |
| 1:36 | Bridge | The rules: a cold water bath (no cave, no shelf), 12 months crossed out, *stracciatella* = "little rags", asphodel leaves (green is fresh, brown is too late, amore), 6 oz, eat it tonight, *Mangia!* |
| 1:56 | Chorus 3 | Confetti, the mirror ball, the vocoder's *BUR·RA·TA* |
| 2:14 | End card | *48 HRS. EAT IT TONIGHT.*, the eight steps, *which cheese next? 👇*, Marco's *Ciao!* |

## Files

| File | What it does |
|---|---|
| `burrata.html` | The video. `frame(t)` draws any moment; `?cut=hook` adds the hook cut's title card. |
| `video_data.py` | Reads the cues `songs.py` writes beside a render and adds the kick, snare and level per frame. |
| `italy.cjs` | Italy from Natural Earth (the `world-atlas` package, 1:50m) with d3-geo's Mercator, and Andria's pin. |
| `render.cjs` | Renders the frames in parallel pages and muxes them with the song (true peak kept under -1 dBTP after AAC). |

## Build

```sh
python3 -I ../src/songs.py <render dir> 4             # the song and "04 Burrata (Pull Me Apart).cues.json"
python3 -I video_data.py "<render dir>/04 Burrata (Pull Me Apart).wav" <data dir> burrata
NODE_PATH=<folder with d3-geo, topojson-client, world-atlas> node italy.cjs <data dir>
node render.cjs <data dir> "Burrata (music video).mp4" 4
node render.cjs <data dir> "Burrata (hook, 24s).mp4" 4 32 56 hook
```

The page loads Unbounded and Inter from Google Fonts and the flags and emoji come from Noto Color Emoji, so
rendering needs the network and that font (`fonts-noto-color-emoji`). The song's audio in the video is the
same master as the MP3 (the render is bit-identical).

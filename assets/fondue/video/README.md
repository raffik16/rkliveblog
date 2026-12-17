# Life Is a Fondue: the TikTok video

A 2:12 vertical animation (1080 × 1920, 30 fps) of the song as five rules, plus a 21-second cut of its yodel and
first hook. Posting notes are in [POSTING.md](POSTING.md).

## What's in it

- **The pot:** a red caquelon on its flame, in the Alps at night.
- **The friends:** six bread cubes on long forks around the pot.
  - She is the one with the pink fork and the bow; her mouth moves on every syllable she sings and every word
    she raps.
  - The other five shout the answers (*FONDUE!*, *LOW!*, *SAME POT!*, *YOU PAY!*, *STAY!*) when the crowd does.
- **The rules:** a counter at the top fills as each rule is sung.
- **The fondue sounds** in the song are visible moments:
  - the match lights the flame;
  - the plop freezes everything in grey;
  - the scrape lifts the crust out of the pot;
  - the glasses clink on the toast.

| Time | Section | On screen |
|---|---|---|
| 0:00 | Tag | The cover: *LIFE IS A FONDUE · 5 RULES 🫕 · the best one is at the bottom*; a match is struck and the burner lights |
| 0:02 | Intro | The friends arrive on their forks. Garlic rubbed round the pot; Gruyère and Vacherin, half and half; wine and kirsch poured in; the flame turned to LOW; a stir; the yodel echoing off the peaks |
| 0:12 | Hook | The drop: forks dip on the beat. The five rules, one per line, with the counter. The friends' answers pop |
| 0:31 | Verse | 22: too hot (the pot boils and burns). 25: too cold (frozen, a fork stuck upright). Now low and slow (150°F), a splash of wine, a little sour, chemistry |
| 0:51 | Build 2 | PLOP: everything freezes and goes grey. *WHO DROPPED THE BREAD?!* The three Swiss forfeits. The guilty bread runs through the snow; a cheese pull stretches into the drop |
| 1:01 | Hook 2 | The rules again |
| 1:20 | Bridge | A warm room with snow at the window. One pot, five forks; somebody always dropped their bread; laughing till they cry. The pot turns see-through and shows *la religieuse*; the crust is lifted out, glowing; *if you stay*; the match again |
| 1:40 | Hook 3 | Up a tone: confetti, everything |
| 2:00 | At the table | Glasses clink: *SANTÉ*. The end card: the five rules and *who always drops their bread? 👇*, which loops back to the cover |

## Files

| File | What it does |
|---|---|
| `fondue.html` | The video. `frame(t)` draws any moment; `?cut=hook` adds the short cut's title card and its last-second pointer to the full song |
| `video_data.py` | Reads the cues `songs.py` writes beside a render and adds the kick, snare and level per frame |
| `render.cjs` | Renders the frames in parallel pages and muxes them with the song (true peak kept under -1 dBTP after AAC), then caps the upload copy at 3.5 Mbit/s |

## Build

```sh
python3 -I ../src/songs.py <render dir>              # the song and "Life Is a Fondue.cues.json"
python3 -I video_data.py "<render dir>/Life Is a Fondue.wav" <data dir> fondue
node render.cjs <data dir> "Life Is a Fondue (music video).mp4" 4
node render.cjs <data dir> "Life Is a Fondue (hook, 21s).mp4" 4 10.2 31.84 hook
```

The page loads Unbounded and Inter from Google Fonts, and its icons are Noto Color Emoji, so rendering needs
the network and that font (`fonts-noto-color-emoji`). The audio in the video is the same master as the MP3.
The facts on screen have their sources in the song's README.

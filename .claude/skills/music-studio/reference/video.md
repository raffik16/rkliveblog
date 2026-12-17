# Music videos for TikTok, Reels and Shorts

Every video so far is drawn in code, one frame at a time, from the song's own timeline. The lyrics, mouths,
steps and flashes therefore land on the music exactly. Four of them work this way:

- the Bite Size launch reel, in `assets/queso-shower/launch`;
- the Queso video, in `assets/red-eye/video`;
- the Burrata video, in `assets/cultured/video`;
- the Life Is a Fondue video, in `assets/fondue/video`.

Copy the newest one (Fondue) for the next video. It adds three things:

- **Sound-effect cues:** `kind: 'sfx'` in the cues JSON, so the page can show each sound when it plays.
- **A rule counter:** a numbered list stands in for steps.
- **Emoji icons in the canvas:** `emoji()` draws with Noto Color Emoji, which is quicker than drawing every
  prop.

## The pipeline

```sh
python3 -I ../src/songs.py OUT 4                      # the song and "OUT/04 <title>.cues.json"
python3 -I video_data.py "OUT/04 <title>.wav" DATA name   # DATA/name.json: cues, tempo, kick/snare/level per frame; DATA/name.wav
NODE_PATH=<scratchpad>/vnode/node_modules node italy.cjs DATA   # only if a map is drawn (d3-geo, topojson-client, world-atlas)
node ../../../.claude/skills/music-studio/scripts/stills.cjs name.html STILLS --data Q=DATA/name.json 0 2 16 40   # stills first
node render.cjs DATA "<Title> (music video).mp4" 4    # all frames, 4 pages in parallel, then the mux
node render.cjs DATA "<Title> (hook, 24s).mp4" 4 32 56 hook   # a cut: seconds 32 to 56 with its own title card
```

- **The cues:** `songs.py`'s `render()` writes `<title>.cues.json` beside every WAV. It holds `title`,
  `bpm`, `beat`, `bpb` and `cues`, each cue with a `t` (seconds) and a `kind`:
  - `section` has a `name`.
  - `line` (spoken) has `id`, `who`, `text`, `dur`, and `words` as `{w, t, e}`, where the forced alignment
    found each word, moved to where the take sits in the song.
  - `sung` has `id`, `k`, `who`, `text`, `dur`, `words`, and `syl` (each syllable's start and end, from the
    melody).
  - `gang` has `text`.
  - `vocoder` has its word.
- **`video_data.py`** adds `fps` (30), `duration`, and the kick, snare and level per frame, measured from
  the master. It copies the audio as `name.wav`.
- **The page** (`burrata.html`) is a fixed 1080 × 1920 stage: a canvas for the world and the characters,
  with HTML layers on top for the header, step bar, fact, lyric, pops, cover, end card and flash.
  - `window.Q` is the data, injected before load.
  - `window.frame(t)` draws any moment, and no state carries between frames, so frames can render in any
    order on parallel pages.
  - The page sets `body[data-ready]` once the fonts load.
  - `?cut=hook` switches on the cut's title card, and `?id=` passes the identity build folder for the logo.
- **`render.cjs`** splits the frames across pages and saves JPEG screenshots at quality 93. Then:
  1. `assets/queso-shower/launch/mux.cjs` muxes them into a master, H.264 at crf 16 with AAC at 256k. It
     measures the decoded true peak and lowers the gain until it is at -1 dBTP or lower, because AAC
     overshoots dense masters by 1.5 to 3 dB.
  2. `render.cjs` re-encodes the upload copy from that master at crf 20, with `maxrate 3500k` and
     `bufsize 7000k`, copying the audio. The uncapped master was 163 MB; the upload copy is 68 MB.

  Cuts get 10 ms fade-ins and 40 ms fade-outs so they don't click.
- **Speed:** the full 2:23 video (4,290 frames) renders in about 6 minutes on 4 pages, and the 24-second
  hook in about 1 minute.

## Needs

- **Playwright and Chromium** are already installed: `require('playwright')` works from any folder. Don't
  install another Playwright.
- **`fonts-noto-color-emoji`** draws flags and emoji. Without it they render as boxes.
- **The network:** the pages load Unbounded and Inter from Google Fonts.
- **npm packages for maps** (`d3-geo`, `topojson-client`, `world-atlas`) go in the scratchpad, never the
  project. Point `NODE_PATH` at them.

## What a video needs (TikTok best practice)

- **A hook in the first second.** Open on a visual, a number and a question together, not a logo or a title
  card. Burrata opened on *THIS CHEESE HAS 48 HRS TO LIVE* over a burrata torn open; Queso opened on *This
  song names 34 cheeses. How many have you tried?*
- **Every word inside the safe zone:** x 120 to 960, y 250 to 1420, for the whole video. The caption,
  buttons and sound bar cover the rest.
- **Captions on screen,** since most people watch muted. Show karaoke lyrics word by word from the cues, in
  each singer's colour, with the facts in big type above them.
- **A reason to keep watching:** a step counter and progress bar (*step 3 of 8*), or a counter running to
  its total (*34 / 34*).
- **Movement on the beat:**
  - the floor or background moves on the beat;
  - the camera breathes on the kick;
  - mouths open on every syllable;
  - a wipe or flash marks every new section.
- **A recap.** Burrata's second chorus shows the eight steps, one card a bar.
- **An ending that loops.** The end card comes back to the first frame's picture, so the loop is seamless.
- **A question for the comments** on the end card (*which cheese next? 👇*).
- **A short hook cut** of 20 to 30 seconds, the pre-chorus and chorus, that loops back into its own first
  line. Its last second says *full song on my page*.

## Checking before the full render

Render stills at the start, middle and end of every scene with `scripts/stills.cjs` (540 × 960, a second
each), and look at them. Each of these was caught in stills on Burrata:

- big type running past the safe zone (the 236 px *48 HRS* was cut to 172 px);
- the fact colliding with the lyric's name label;
- a thermometer's label outside the safe zone;
- a prop over the header;
- characters pushed past the edge in a wide shot;
- recap cards overlapping;
- a cut-open burrata that read as a V-neck collar;
- leaves covering a face;
- the hook's card showing before time 0.

After the render, make a contact sheet of the MP4 itself with `scripts/contact_sheet.sh` and check it. Then
check the encode: `ffprobe` shows h264 1080 × 1920 at 30 fps and AAC at 48 kHz, and the loudness and true
peak print at -1 dBTP or lower.

## Posting

Write `video/POSTING.md` for each video, following `assets/cultured/video/POSTING.md`:

- **The order.** The full video goes first. At over a minute it qualifies for TikTok's Creator Rewards, and
  it keeps working in search. The hook cut follows two or three days later and points to the full one.
- **The caption.** Its first line is a search phrase with the hook (*how burrata is made, in 8 steps 🧀🇮🇹
  (it only lives 48 hours)*). Then the details, the release name, a question, and 4 or 5 hashtags: the
  subject, a community tag (#cheesetok, #learnontiktok), the genre, and a broad tag.
- **The settings:**
  - AI-generated content **on**, since the voices are ElevenLabs.
  - The cover is the first frame.
  - TikTok's auto captions **off**, because they would cover the on-screen lyrics.
  - Duet and Stitch **on**.
  - The sound is named `<Song> - Queso Shower`.
- **After posting:**
  - Pin a comment that continues the series.
  - Answer questions with a short video reply cut from the video.
  - Make a playlist for the series.
  - Reply to comments in the first hour.
  - Post when the followers are online (*Analytics, Followers*).
- **The clean edit.** Videos use the clean version of any explicit song (Queso used *Say cheese,
  everybody!*).

The same 1080 × 1920 MP4 works for Instagram Reels and YouTube Shorts. Instagram's first posts are in
`assets/queso-shower/launch/POSTS.md`, and TikTok's in `TIKTOK.md`.

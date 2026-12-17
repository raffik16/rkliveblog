# Catalog: the act, the releases, the user's taste

## The act

- **Name:** Queso Shower, a masked DJ. The mascot is a mirror ball caught in a queso shower, wearing shades.
- **Where:** quesoshower.com, and @quesoshower on SoundCloud, Instagram and TikTok.
- **The goal:** attractive enough to get shows and make money. Everything public should look like a real
  act's.
- **Identity kit** (`assets/queso-shower/src`):
  - `build.py` builds the logo SVGs;
  - `brand.html` is the guide;
  - `render.cjs` renders the PNGs, profile picture, headers and icons.
- **Colours:** queso `#ffc53d`, ink `#1b0d2a`, night `#2a0f4a`, mirror `#cdc8ea`, glow `#ff5fa2` (the
  accent), and queso light `#ffe27a`, which is used inside the symbol only. Videos use these, plus extra
  colours per scene.
- **Fonts:** Unbounded (Black for headlines, Bold for labels) and Inter.
- **Other places:** the landing page is in `assets/queso-shower/site`, the profile setup in
  `assets/queso-shower/PROFILES.md`, and the launch posts in `assets/queso-shower/launch` (`POSTS.md` for
  Instagram, `TIKTOK.md` for TikTok).
- **Privacy:** the act's pages, posts and metadata never name or link the owner or their personal blog.

## Never Looked Better (album 1)

One weekend, from Friday 5:59 pm to Saturday 6:10 am, told through dance genres. Her voice is the saved
*Bite Size vocal*: a designed woman with a French accent. The hook is *falling in love on the weekend... love
never looked better with you*.

| # | Song | Genre | Length | Master |
|---|---|---|---|---|
| 1 | Out of Office | tech house | 2:56 | -8.1 LUFS |
| 2 | Golden Hour | moombahton | 2:55 | -8.6 |
| 3 | Plus One | UK garage / bassline | 2:40 | -8.1 |
| 4 | Can't Hear You | drum & bass | 2:36 | -7.8 |
| 5 | Bite Size | heavy dubstep, also live at /drop | 1:53 | -7.8 |
| 6 | Don't Let It End | acid techno | 2:59 | -7.8 |
| 7 | Say It Back | 2-step | 2:32 | -9.1 |

- **Code** is in `assets/never-looked-better/src`, and its README lists every command. The vocals and their
  notes are in `assets/never-looked-better/vocals`.
- **Release files:** `export.py` writes 24-bit WAVs, MP3s, stems and premasters. The SoundCloud bundle is
  `soundcloud/bundle.py`: tagged FLACs with embedded art, plus `UPLOAD.md` with every field to paste.
- **Rights:** its vocals were made on ElevenLabs' **free plan**, so the album is non-commercial. Every title
  ends in *(vocals: elevenlabs.io)*, it has no Buy link, and it can't go to stores. Upgrading later doesn't
  clear audio already made; to sell it, the vocals would have to be made again on a paid plan. SoundCloud's
  rules require saying it's AI-made, and the descriptions do.

## Red Eye (album 2)

A red-eye flight from LAX to JFK in one night, West Coast to East Coast hip-hop production. Every song is at
98 BPM.

| # | Song | When, where | Lane |
|---|---|---|---|
| 1 | Wheels Up | 11:55 pm PT, LAX | G-funk: whine lead, talkbox, Rhodes |
| 2 | Lifted | 1:05 am PT, 30,000 ft | stadium anthem; a real crowd answers at half, then full |
| 3 | Queso | 2:40 am MT, over the Rockies | reggaeton love song to cheese, 34 cheeses, a world tour; clean edit for TikTok |
| 4 | Red Eye Lit | 5:20 am ET, over Ohio | chipmunk soul, horns |
| 5 | Final Approach | 6:50 am ET, descending | the fire one: the template for the rest; 33 US cities named |

- **Code** is in `assets/red-eye/src`. Lyrics and costs are in `LYRICS.md`, and the plan in `ALBUM.md`.
- **Video:** Queso's video is in `assets/red-eye/video`.
- **Versions:** it is explicit, and every explicit line has a clean twin.
- **Credits:** about 2,850, on a paid plan, so it can be released commercially.

## Cultured (EP)

Five cheeses, five genres. Each song walks its cheese's real process in US units and hides one true story.

| # | Song | Genre | Length | Who |
|---|---|---|---|---|
| 1 | Parmigiano (Nonno's Waltz) | Italian folk waltz | 2:15 | Nonno, then the village |
| 2 | Roquefort (Down Into the Stone) | dark chanson | 2:03 | her |
| 3 | Époisses (Wash It) | slow-burn funk | 2:03 | the Baron raps, she sings the hook |
| 4 | Burrata (Pull Me Apart) | Italo disco | 2:23 | Marco and her |
| 5 | Mimolette (Let the Mites In) | new wave | 2:09 | her deadpan robot and the gang |

- **Code** is in `assets/cultured/src`, and the lyrics are in `LYRICS.md`.
- **Videos:** Burrata's full video and its 24-second hook cut are in `assets/cultured/video`.
- **Credits:** about 3,870, made up of the takes 1,340, singing 2,199, alignment 140 and tests 187.

## Life Is a Fondue (single)

Life is a fondue: keep the fire low, everybody in the same pot, nobody eats alone, drop your bread and you
pay, and the best part (the crust at the bottom, *la religieuse*) only goes to the ones who stay. Red Eye's
fire at 98 BPM with an Alpine twist (cows' bells, an alphorn, a Swiss accordion, a yodel) and seven fondue
sound effects from ElevenLabs inside the beat. 2:12, -8.0 LUFS.

- **Code** is in `assets/fondue/src`. Lyrics are in `LYRICS.md`, and the sounds and credits are in the README.
- **Video:** a 2:12 TikTok video and a 21-second cut are in `assets/fondue/video`. The song is told as five
  rules, with bread friends on forks and the fondue sounds as moments on screen.
- **Credits:** 723: sound effects 185, takes 294, alignment 33, singing 211.

## Credits so far

The account started Red Eye with 38,000 credits on a promo plan. Since then it has spent about 2,850 on
Red Eye, 3,870 on Cultured and 723 on the fondue single. The API key can't read the balance, so ask the user for it before a big
spend.

## What the user asked for, liked and cut

Read this before proposing anything. It's what their own messages said.

- **Heavy and hooky.** The first track was "heavy, heavy, heavy dubstep". Hooks should hit like industry
  releases.
- **Album 1 is all female, with a European accent.** Later releases added male characters where the story
  needs them.
- **Teasers before full songs.** They want to hear a taste of each song and kill songs on their taste
  before full builds. Of album 1's nine hook demos they kept 1, 2, 3, 4, 6 and 7. Red Eye's teasers led to
  renames, a cut and a rewrite.
- **Fire, tight and short.** On Red Eye:
  - make the beat "absolute fire";
  - give every song the same tempo and vibe as the favourite (Final Approach);
  - keep "ups and downs";
  - keep every song under 2 minutes, cutting redundancy.
- **Swearing is fine** when it brings a song together, with clean versions.
- **Crowds must sound like real fans,** not a robot: the first answer quieter, at half the level, and the
  second at full.
- **Cheese is the brand's subject.** Turb was rewritten as Queso ("evoke emotion"), then extended to teach
  34 cheeses. Cultured has one song per cheese, from their draft, with permission to change it: "dont need to
  be 1:1 if you think things can be funnier and better". Funnier, with true stories, is what they liked.
- **They spot mistakes on screen.** They caught *KAY-SO*. Captions must spell things right.
- **Videos use every best practice.** They post the full video first and wanted the caption ready to paste.
- **Reduce ElevenLabs credit use** wherever possible, and research ways to spend less.
- **Make it relatable.** The fondue single was asked to "invoke emotion and make a relatable life connection",
  with real fondue sounds from ElevenLabs in the song.
- **No Suno.** They want the same method every time: music in code, voices from ElevenLabs.
- **References are for craft only.** They named big producers and rappers as references for album 1 and
  Red Eye. Take the craft (tempo, drums, sound design, arrangement), never names, samples or riffs. Red Eye's
  `ALBUM.md` shows how: lineages described, no names.

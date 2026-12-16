# Red Eye: vocal takes

Made with ElevenLabs (elevenlabs.io) on the Starter plan, which includes a commercial licence, by
`../src/burn_teasers.py`. Every voice is female and designed or chosen for this album; none is a copy of a
real person's voice. `index.json` (written by `../src/cut.py`) says where each line starts and ends.

| File | Voice | Made with |
| --- | --- | --- |
| `her_*.mp3` | Her: the saved "Bite Size vocal", the act's hook singer | eleven_v4, text to speech with timestamps; each hook said more than once, one take with `[sings]` |
| `her_00_tag.mp3` | Her: the producer tag, *Queso... Shower.* | eleven_v4 |
| `design_crew_a_{0,1,2}.mp3` | Crew A: three raspy Los Angeles hype women, every shout in the teasers | Voice design (eleven_ttv_v3): the three previews are three voices |
| `design_crew_b_{0,1,2}.mp3` | Crew B: three bright, sharp New York hype women | Voice design (eleven_ttv_v3) |
| `design_captain_{0,1,2}.mp3` | The captain: a calm, dry American pilot | Voice design (eleven_ttv_v3) |
| `her_x*.mp3` | Her: the explicit hook lines | eleven_v4, by `../src/burn_explicit.py` |
| `crew_a_x.mp3`, `crew_b_x.mp3` | The crew's explicit shouts, each twice | eleven_v4 with the saved crew voices (`voices.json`) |

`voices.json` holds the three voices saved from the designs (crew A preview 0, crew B preview 0, captain
preview 0). `*.timing.json` holds the character times of each text-to-speech file. `design_*.json` holds each design's
description, text and generated voice ids, so a preview can be saved as a voice for the full songs.

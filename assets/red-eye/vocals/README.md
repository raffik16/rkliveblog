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
| `her_x10_round2.mp3`, `crew_*_x2.mp3` | Round two: *Lifted!*, *Red eye lit!*, *Brace for impact!* | eleven_v4, by `../src/burn_round2.py` |
| `her_x11_queso.mp3` | Round three: Queso's sung hook, one take | eleven_v4, by `../src/burn_round3.py` |
| `her_x12_round3.mp3` | Round three: Queso's verse, break, whisper, outro, the cheese roll call, *¡Qué rico!*, and the 32-city roll call, one line per paragraph | eleven_v4_turbo (half the credits) |
| `crew_a_x3.mp3` | Round three: the city roll call for the crowd, *New York!*, *¡Wepa!*, *¡Dale!* | eleven_v4_turbo |
| `captain_x1.mp3` | Round three: the captain announcing the cheese cart | eleven_v4_turbo |
| `her_x13_round4.mp3` | Round four: *Around the world!*, the world tour's cheese names (spelled for the voice), Camembert, Gorgonzola, and the clean Époisses line | eleven_v4_turbo, by `../src/burn_round4.py` |
| `crew_a_x4.mp3`, `crew_b_x3.mp3` | Round four: the countries the crowd shouts back, and the clean sign-off *Say cheese, everybody!* | eleven_v4_turbo |

`voices.json` holds the three voices saved from the designs (crew A preview 0, crew B preview 0, captain
preview 0). `*.timing.json` holds the character times of each text-to-speech file. `design_*.json` holds each design's
description, text and generated voice ids, so a preview can be saved as a voice for the full songs.

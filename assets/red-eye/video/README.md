# Queso: the music video

A 2:20 vertical video for TikTok (1080 × 1920, 30 fps) that teaches every cheese in the song as she sings
it. *This song names 34 cheeses*: each one gets a sticker drawn in code, its flag, the animal its milk comes
from and one thing worth knowing, and the world tour lights up a map pin by pin. The posting notes are in
[POSTING.md](POSTING.md).

The video is drawn one frame at a time from the song's own timeline. `songs.py` records every word, cheese,
crowd shout, section and drop it places (in seconds, from the beat grid and the takes' word timings), so the
words, cards, pins and flashes land on the music exactly.

| Time | Section | On screen |
|---|---|---|
| 0:00 | Tag | *This song names 34 cheeses, from 20 countries. How many have you tried?* (the cover) |
| 0:02 | Build | The cabin window over the Rockies, the captain's announcement, the cheese cart rolling in, *QUE-* stuttering |
| 0:12 | Drop | The hook, word by word, over colour bursts on every dembow snare: aging wheels in a cave, Brie in a heart, blue veins and crystals, a cheese moon |
| 0:32 | Groove | Cheese school: Parmigiano, Roquefort, Manchego, Oaxaca, Époisses |
| 0:51 | Break | Bonus: Brazil's Romeu e Julieta (Minas cheese and guava) |
| 1:01 | Build 2 | Emmental: its holes are eyes (they look back at you), then it goes blind |
| 1:11 | Drop 2 | A literal queso shower: every cheese raining round the mirror ball in shades |
| 1:31 | World tour | Sixteen cheeses on the map, Mexico round the world to California, the crowd shouting each country |
| 2:00 | Escalation | The roll call: twelve cheeses slam into a grid, the counter hits 34 / 34 |
| 2:10 | Outro | One wheel in the dark: *some things only get better in the dark* |
| 2:15 | Sign-off | *Say cheese!* A camera flash, and the group photo of all 35 |

## Files

| File | What it does |
|---|---|
| `cheeses.js` | Every cheese drawn in code (a tiny 3D model per cheese: wheels with a wedge out, wedges, blocks, balls, discs, one camera, one light, ink outlines, a sticker border) and what to know about each. |
| `sheet.html` | All the drawings on one page, to check them. |
| `video_data.py` | Reads the cues `songs.py` wrote beside the render and adds the kick, snare and level per frame: `queso.json`. |
| `map.cjs` | The world map: Natural Earth countries (the `world-atlas` package), d3-geo's Natural Earth projection, a pin per cheese: `map.json`. |
| `queso.html` | The video. `frame(t)` draws any moment; the renderer calls it for every frame. |
| `render.cjs` | Renders the frames in parallel pages and muxes them with the song (true peak kept under -1 dBTP after AAC). |

## Build

```sh
# the song, with its timeline: 3c is Queso's clean edit (writes "03 Queso (clean).cues.json" beside the WAV)
python3 -I ../src/songs.py <render dir> 3c
python3 video_data.py "<render dir>/03 Queso (clean).wav" <data dir>
# the map: d3-geo, topojson-client and world-atlas from npm, installed anywhere outside the project
NODE_PATH=<that folder>/node_modules node map.cjs <data dir>
# the logo files (see ../../queso-shower/src)
python3 ../../queso-shower/src/build.py "Unbounded[wght].ttf" <identity dir>
node render.cjs <data dir> <identity dir> "Queso (music video).mp4" 3
```

The page loads Unbounded and Inter from Google Fonts and draws the flags with the Noto Color Emoji font, so
rendering needs the network and that font (`fonts-noto-color-emoji`).

## The facts

Every card was checked. The less familiar ones against these sources:

- **Wara** (Nigeria), curdled with *Calotropis procera* (Sodom apple) leaf extract by Fulani cheesemakers:
  [PubMed 32994945](https://pubmed.ncbi.nlm.nih.gov/32994945/), [FAO AGRIS](https://agris.fao.org/search/en/records/65df8c2b0f3e94b9e5d9aca8)
- **Domiati** (Egypt), salt added to the milk before the rennet, named for Damietta:
  [Wikipedia](https://en.wikipedia.org/wiki/Domiati)
- **Kesong puti** (Philippines), carabao milk, sold wrapped in banana leaves:
  [Wikipedia](https://en.wikipedia.org/wiki/Kesong_puti), [Slow Food Ark of Taste](https://www.fondazioneslowfood.com/en/ark-of-taste-slow-food/kesong-puti/)
- **Monterey Jack** (California), first made by the Franciscan friars of Monterey's missions:
  [Wikipedia](https://en.wikipedia.org/wiki/Monterey_Jack)
- **Chhurpi** (Nepal), yak and chauri milk, so hard a piece takes about an hour to eat:
  [Wikipedia](https://en.wikipedia.org/wiki/Chhurpi), [BBC](https://bbc.in/3ArZHmR)
- **Rubing** (Yunnan, China), acid-set goat cheese, pan-fried: [Wikipedia](https://en.wikipedia.org/wiki/Rubing)

The rest are the textbook facts of their protected designations: Parmigiano Reggiano's 12-month minimum
and tyrosine crystals; Roquefort's Combalou caves and their fleurines; Manchego's esparto-grass zigzag;
Époisses washed in Marc de Bourgogne; Emmental's eyes from bacterial CO₂ ("blind" without them); feta's
protection in 2002; Gruyère's five-month minimum; about 400 litres of milk to a wheel of Comté; Stilton,
which can't legally be made in Stilton.

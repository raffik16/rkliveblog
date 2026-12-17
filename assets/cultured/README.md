# Cultured: five cheese songs

**Queso Shower.** Five cheeses, five genres. Every song walks its cheese's real process, step by step, in US
units, and hides one true story in the middle. Lyrics: [LYRICS.md](LYRICS.md).

| # | Song | Cheese, where | Genre | Tempo, key | Length | Who |
|---|---|---|---|---|---|---|
| 1 | Parmigiano (Nonno's Waltz) | Parmigiano Reggiano, Emilia-Romagna | Italian folk waltz, 3/4: accordion, mandolin tremolo, oom-pah-pah | 138, C, last chorus up to D | 2:15 | Nonno, then the whole village on the chorus |
| 2 | Roquefort (Down Into the Stone) | Roquefort, Roquefort-sur-Soulzon | dark chanson: upright bass, brushes, piano, muted trumpet, cave drips | 84 swung, D minor | 2:03 | her, half-spoken verses, sung chorus |
| 3 | Époisses (Wash It) | Époisses, Burgundy | slow-burn funk: slap bass, wah guitar, horn stabs | 96, E minor | 2:03 | the Baron raps, she sings the high hook with him an octave under |
| 4 | Burrata (Pull Me Apart) | Burrata, Andria (Puglia) | Italo disco: octave bass, poly synths, handclaps, vocoder | 120, A minor | 2:23 | Marco and her, a duet |
| 5 | Mimolette (Let the Mites In) | Mimolette, Lille | new wave: jittery guitar, combo organ, gang shouts | 152, A major | 2:09 | her, deadpan robot, and a gang of five voices |

Loudness: the acoustic two sit at -11 and -12 LUFS, the dance three at -9 to -10, every master at -1 dBTP or
lower (decoded MP3s too). The voice sits 1.4 to 2.2 dB over the band in every song, so every fact is heard.

## Videos

- **Burrata (Pull Me Apart)** for TikTok: a 2:23 animated music video that teaches the eight steps as they're
  sung, and a 24-second loop of its hook. Italo disco on screen, karaoke lyrics, a step counter, both
  characters singing. How it's made: [video/README.md](video/README.md); how to post it: [video/POSTING.md](video/POSTING.md).

## What changed from the draft

Your draft's processes, four of its five choruses and many of its best lines are all here. What's new is funnier,
and mostly true stories:

- **Parmigiano**: Nonno tells it to the grandkids. The curd mass split in two are **twins** (*gemelli*). At twelve
  months the hammer man taps every wheel: ring true and it gets the fire brand; sound hollow and they scratch off
  the name ("We don't talk about it"). A bank in Emilia takes wheels as collateral for a loan. Don't throw the rind
  away: soup.
- **Roquefort**: the legend: a shepherd left his lunch in a cave to chase a girl. 1411, the king gives the
  village the caves; 1925, France's first appellation. Punchline: "He never got the girl. But we got Roquefort."
- **Époisses**: Brillat-Savarin's "king of all cheeses", nearly lost after the war and brought back by one farm
  family in 1956, the (rumored) Paris metro ban, "eat it with a spoon", and "Somebody open a window!"
- **Burrata**: born from leftovers, wrapped in asphodel leaves (green leaves, fresh cheese), *stracciatella*
  means "little rags", and it has to be eaten tonight.
- **Mimolette**: "It looks like a cantaloupe. It is not a cantaloupe." Nothing rhymes with orange. Louis XIV
  wanted a French Edam, so it was dyed orange (carrot juice first). De Gaulle loved it. In 2013 the FDA held a
  ton at the border over its mites (more than six per square inch); it came back in 2014.

Fixed on the way: Mimolette's weight was dropped (sources say 2 to 3 kg), Roquefort's "six pounds a wheel" no
longer reads like six pounds of salt, and Roquefort's milk is "warm, not hot" (the rules cap it at 93°F).

## How it's made

The band is code, as on the first two albums: Karplus-Strong strings (mandolin, upright and slap bass, guitars),
musette accordion reeds, a combo organ, brushes, a cave reverb, the Italo synths, all in `src/band.py`. No samples.

The voices are ElevenLabs. Three new ones were designed for this EP and kept in the account: **Nonno** (a warm
old cheesemaker from Emilia), **Marco** (a young charmer from Puglia), **the Baron** (a deep funk frontman). Her
voice and Red Eye's two crew voices do the rest. The gang and the village crowd are all five voices, spread into
a crowd in code.

The singing is new. Text to speech can't sing, so every sung line goes through three steps:

1. Spoken plainly (Turbo), then **force-aligned** so every word is where it really is.
2. `src/singer.py` moves each syllable onto its written note (`src/melodies.py`, one note per syllable): the
   vowel stretched onto the note, the consonants kept as said, the vowel rebuilt at the exact pitch from the
   voice's own tone. That's the guide: a robot, but singing the right melody in the right voice.
3. **Voice Changer v2, singing mode**, re-sings the guide in the same voice. It follows the melody and the
   timing (to 0 ms), and in the mix each line gets a light pitch nudge the way a vocal producer would.

Spoken lines (the chanson verses, the funk raps, every joke) are used as ElevenLabs said them. Mimolette's robot
is the guide itself, on purpose.

## ElevenLabs credits

| What | Credits |
|---|---|
| Every line, one take each, Turbo (13 requests) | 1,340 |
| Voice Changer v2: 220 seconds of singing, every sung part once (choruses reuse it) | 2,199 |
| Forced alignment of the takes (the gang's shouts added later, 15) | 140 |
| A singing test, and a pilot sent with a broken guide (my mistake, re-done) | 187 |
| Three voice designs (the API doesn't report their cost) | ? |
| **Total** | **about 3,870**, roughly a tenth of the 38,000 |

## Rebuild

```sh
cd src
python3 -I burn.py ../vocals design          # designs (already done; saved voices are in vocals.json)
python3 -I burn.py ../vocals takes           # every line (skips what exists)
python3 -I burn.py ../vocals align           # forced alignment of every take (skips what exists)
python3 -I cut.py ../vocals                  # index the takes
python3 -I guides.py                         # the sung guides (vocals/guides; WAVs not kept in git)
python3 -I burn.py ../vocals sing            # Voice Changer v2 (skips what exists)
python3 -I songs.py OUT [1 2 3 4 5]          # the five songs, mixed and mastered, with cue files
python3 -I export.py OUT OUT/mp3             # tagged 320k MP3s, true peak checked after decoding
python3 -I sheet.py > ../LYRICS.md           # the lyric sheet
```

Needs Python 3 with numpy and ffmpeg (with rubberband), plus `../never-looked-better/src/lib` and
`../red-eye/src/hiphop.py` (the studio, the crowd, the horns, the piano).

## Sources for the facts

- Parmigiano Reggiano: [Consortium, seals and marks](https://www.parmigianoreggiano.com/en-US/product-guide-seals-and-marks) (downgraded wheels lose their marks); Credem's cheese-backed loans since 1953 ([coverage](https://hartdesign.com/industry-news/inside-italys-secret-cheese-bank-where-parmigiano-reggiano-becomes-financial-gold/))
- Roquefort: [Wikipedia](https://en.wikipedia.org/wiki/Roquefort) (the legend, 1411, the 1925 AOC, milk never heated above 93°F, dry salting)
- Époisses: [French Wikipedia](https://fr.wikipedia.org/wiki/%C3%89poisses_(fromage)) (the orange is bacteria, dye is banned; Brillat-Savarin; the 1956 revival)
- Burrata: [Wikipedia](https://en.wikipedia.org/wiki/Burrata) (leftovers, asphodel leaves, Andria)
- Mimolette: [Wikipedia](https://en.wikipedia.org/wiki/Mimolette) (Louis XIV, carrot juice, de Gaulle, the 2013 hold); [Dairy Reporter](https://www.dairyreporter.com/Article/2013/08/06/Mimolette-cheese-mite-be-restricted-by-FDA/) (six mites per square inch)

**Rights:** as with Red Eye, ElevenLabs audio is cleared for release on a paid plan; on the free plan it needs
the credit and can't be used commercially.

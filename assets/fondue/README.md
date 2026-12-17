# Life Is a Fondue

**Queso Shower, a single.** Life is a fondue. Keep the fire low. Everybody is in the same pot, and nobody eats
alone. Drop your bread and you pay. And the best part, the crust at the bottom, only goes to the ones who stay.
Lyrics: [LYRICS.md](LYRICS.md).

| Song | Subject | Genre | Tempo, key | Length | Who |
|---|---|---|---|---|---|
| Life Is a Fondue | Cheese fondue, and getting through life with your people | fire hip-hop with an Alpine twist | 98, F minor (hook in A♭ major), last hook up a tone | 2:12 | her, with five friends at the table as the crowd |

## The song

It's built like Red Eye's fire songs: big call-and-response hooks, drops that land after a gap, and a bridge
where the drums drop out.

**The hook** is the whole idea in eight lines, with the friends shouting back:

- *Life is a fondue (FONDUE!)*
- *keep the fire low (LOW!)*
- *everybody in the same pot (SAME POT!)*
- *nobody eats alone*
- *drop your bread, you pay (YOU PAY!)*
- *the best part's at the bottom, so stay, stay, stay (STAY!)*

**The verse** is the life story:

- too hot at twenty-two (burned the bottom);
- too cold at twenty-five (seized up);
- now low and slow, with a splash of white wine, because *a little sour keeps it smooth*. That's literally
  how fondue works: the wine's acid keeps the cheese from splitting.

**Build 2** stops the music for the oldest fondue rule. A piece of bread plops into the pot, the table yells
*WHO DROPPED THE BREAD?!*, and she laughs: *buy a round, sing a song, or run through the snow!*

**The bridge** is the heart of it: *When we had nothing, we had one pot and five forks. Somebody always
dropped their bread. We laughed till we cried.* Then the crust at the bottom of the pot, which the Swiss call
*la religieuse*: *It's the best part. You only get it if you stay.* A fork scrapes it off the bottom, a match
is struck again, and the last hook goes up a tone. It ends at the table: friends laughing, glasses clinking,
*Santé*, and a yodel echoing far away.

## The video

A 2:12 TikTok music video and a 21-second cut, in `video/`. Six bread friends on forks around the pot act out
the song as five rules, and the fondue sounds become things you see: the match lights the flame, the plop
freezes everything, the crust is lifted out of the pot, the glasses clink. How it's made:
[video/README.md](video/README.md); how to post it: [video/POSTING.md](video/POSTING.md).

## The fondue sounds

All seven are new sound effects from ElevenLabs, each with a set length, so they cost 10 credits a second.
They're part of the arrangement, not decoration:

| Sound | Where it is |
|---|---|
| A match struck, the burner catching | The first second, and again right before the last hook (*light it up again*) |
| The pot bubbling (a seamless loop) | The bed under the intro, the verse, the stop and the bridge; the song's heartbeat |
| Forks clinking on the pot | Cut into single clinks and played as a percussion part, on the offbeats |
| A cheese pull | The riser into the drops |
| Bread plopping into the pot | The stop in build 2 |
| A fork scraping the crust off the bottom | The bridge, on *la religieuse* |
| Friends laughing, then a toast | The bridge after *we laughed till we cried*, and the ending |

The Alpine part is built in code like the rest of the band:

- **Cows' bells:** inharmonic partials and a clank on each strike.
- **An alphorn:** long notes that swell in and scoop up into pitch.
- **A Swiss accordion:** dry reeds, not musette. It plays polka offbeats in the verse and holds long
  chords in the bridge.

Under all of it is Red Eye's fire: the stadium kit, the sliding 808, timpani rolls, horn stabs, strings,
and the choir under the second hook.

## How it's made

As on Cultured, ElevenLabs gives the voices, and the sound effects this time; everything else is code
(`src/`, a copy of Cultured's pipeline):

- **Her lines:** every line was spoken once on Turbo and force-aligned. The rapped lines have their pauses
  trimmed to rap length (`tightened` in `src/songs.py`), so nothing is sped up.
- **The hook and the yodel:** moved onto their melodies in code, then re-sung by Voice Changer v2 in singing
  mode. The sung lines landed within 4 to 14 cents median of their notes, with a timing offset of 0 ms. The
  hook was sung once; its repeats reuse that performance, and the last hook is pitched up a tone.
- **The friends' crowd:** five voices (Red Eye's two crew voices, plus Marco, the Baron and Nonno from
  Cultured), each shouting every answer once, spread into a crowd of 24 (40 in the last hook).

## ElevenLabs credits

| What | Credits |
|---|---|
| Seven sound effects, 18.5 seconds | 185 |
| Every line, one take each, Turbo (6 requests, 1,467 characters) | 294 |
| Forced alignment | 33 |
| Voice Changer v2: the hook and the yodel, 21 seconds | 211 |
| **Total** | **723** |

## Rebuild

```sh
cd src
python3 -I burn.py ../vocals sfx            # the fondue sounds (skips what exists)
python3 -I burn.py ../vocals takes          # every line (skips what exists)
python3 -I burn.py ../vocals align          # forced alignment
python3 -I cut.py ../vocals                 # index the takes
python3 -I guides.py                        # the sung guides (vocals/guides; WAVs not kept in git)
python3 -I burn.py ../vocals sing           # Voice Changer v2 (skips what exists)
python3 -I songs.py OUT                     # the song, mixed and mastered, with its cue file
python3 -I export.py OUT OUT/mp3            # the tagged 320k MP3, true peak checked after decoding
python3 -I sheet.py > ../LYRICS.md          # the lyric sheet
```

Rebuilding needs:

- Python 3 with numpy, and ffmpeg with rubberband;
- Red Eye's `src/` (the fire and the crowd), Cultured's `src/band.py` (the accordion) and Never Looked
  Better's `src/lib` (the studio).

The checks in the music-studio skill (`.claude/skills/music-studio`) all pass:

- the voice sits +1.6 dB over the band;
- there are no clicks in the mix or the stems, and no lines that collide;
- the hooks are 1.7 dB over the verse and 3.3 dB over the bridge;
- the master is -8.0 LUFS, and the MP3 is -1.1 dBTP after decoding.

## Sources for the facts

- [Fondue (Wikipedia)](https://en.wikipedia.org/wiki/Fondue):
  - the pot rubbed with garlic;
  - moitié-moitié (Gruyère and Vacherin Fribourgeois);
  - white wine and kirsch;
  - the wine's acid keeping it smooth (a fondue curdles when it isn't acid enough);
  - kept warm but never hot enough to burn;
  - *la religieuse*, the toasted crust at the bottom, "almost always lifted out and eaten";
  - losing your bread in the pot: you buy a round, sing a song, or run through the snow.
- [ElevenLabs: Create sound effect](https://elevenlabs.io/docs/api-reference/text-to-sound-effects/convert)
  for the sound-effect call.

**Rights:** made on a paid ElevenLabs plan, so it can be released commercially. When posting, turn on the
AI-generated content label.

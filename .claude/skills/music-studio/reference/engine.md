# The engine: code map, arranging, mixing, genre recipes

Everything renders offline in Python at 44.1 kHz from fixed seeds, so a song renders the same every time,
as long as each song starts from fresh random generators (`render()` resets them with `fresh_random()`).
Re-rendering after a change is free; only ElevenLabs costs credits.

## Code map

| File | What's in it |
|---|---|
| `assets/never-looked-better/src/lib/gb.py` | The groovebox: `SR`, `note('A4')` and `hz(midi)`, filters (`svf`, `onepole_lp`), `reverb`, `delay`, `write`, the sidechain pump, a timeline with swing |
| `.../lib/studio.py` | The studio kit and mix. **Drums:** `kick`, `snare`, `clap`, `hat`, `ride`, `shaker`, `conga`, `rim`, `tom`, `crash`, `impact`. **FX:** `white_riser`, `reverse_swell`. **Bass and leads:** `sub`, `sub_line`, `reese`, `reese_line`, `organ_bass`, `mid_bass`, `acid`, `glide_line`. **Processing:** `eq`, `comp`, `transient`, `sat`, `mono_below`, `width`, `deess`, `softclip`, `oversampled`. **Measuring:** `loudness` (returns LUFS and true peak), `band_levels`, `active_db`. **Mixing:** `band_duck`, `sidechain`, `mixdown`, `master_chain`, `merge` |
| `.../lib/vox.py` | The vocal chain (`chain`), `shift` (rubberband, formants kept), `stretch`, `cut`, `f0_track`, `psola`, `tune_to_notes`, `autotune`, `double`, `chop`, `phone` |
| `.../lib/vt.py` | `read` (anything ffmpeg reads, as float), `yin` pitch, `midi`, helpers for timestamps |
| `assets/never-looked-better/src/songs.py` | `Full`, the song timeline every release uses (below) |
| `assets/red-eye/src/hiphop.py` | **Instruments:** `piano`, `octaves`, `strings`, `brass`, `horns`, `rhodes`, `choir`, `kit(style)`, `timbale`, `guiro`, `scratch`, `chime`, `cabin`, `alarm`. **Crowds and stacks:** `crowd`, `roar`, `stack`, `hype`. **Voice effects:** `vocoder`, `carrier_for`, `talkbox`, `chipmunk`, `fit` (squeezes a clip to a length). Red Eye's `Takes` |
| `assets/cultured/src/band.py` | **Karplus-Strong strings:** `ks`, `mandolin`, `tremolo`, `upright`, `slap`, `guitar_note`, `strum`, `picked_bass`. **Guitar effects:** `wah`, `autowah`, `chorus`. **Reeds and keys:** `accordion` (musette reeds), `stradella`, `stradella_chord`, `organ` (combo), `poly`, `arp_note`, `octave_bass`. **Horns and reeds:** `muted_trumpet`, `clarinet`. **Percussion:** `tambourine`, `tok`, `clink`, `drip`, `brush_sweep`, `brush_tap`, `brush_ride`, `soft_kick`, `simmons`. **Rooms:** `room(x, kind)` |
| `app/drop/engine/*.ts` | Bite Size in Web Audio, live on /drop. `never-looked-better/src/bite/render.cjs` renders it offline in Chromium's OfflineAudioContext |
| `assets/never-looked-better/src/tools/` | `mixreport.py`, `voxratio.py`, `clicks.py`, and `remix.py`, which remixes from stems in seconds |

## The timeline

```python
s = song(120, 70, 4)                         # bpm, bars, beats per bar (Cultured's songs.py wraps Full)
s.end = s.time(70 * 4)                       # beats to seconds; s.beat is seconds per beat, s.n the length in samples
B = lambda bar, beat=0.0: bar * 4 + beat     # a bar and beat as a beat position
s.section('Chorus', 20); cue(s, B(20), 'section', name='Chorus')
y = s._memo(('pstab', tuple(ch)), lambda: band.poly(ch, 0.18, 4200))    # render a sound once
s.add('music', B(20, 0.5), y, 0.38, pan=0.0)                            # place it on a bus
s.kit(20, 8, [(kick, 'x...x...x...x...', 1.0, 0, 'kick'),               # (sound, 16 steps, gain, pan, mark[, bus])
              (hat, 'x.xxx.xxx.xxx.xx', 0.35, 0.3, None, 'tops')])
s.sweeps.append(('music', B(48), B(58), 900, 9000, 'lp'))                # a filter sweep on a bus
s.level(B(44), B(48), -6)                    # turn buses down for a breakdown
s.mutes.append((('drums', 'bass'), B(47, 3), B(48)))                     # a gap before a drop
```

- **Pattern steps:** `x` is 1, `X` is 1.2, `o` is 0.5, `g` is a 0.3 ghost note, the digits 1 to 9 are 0.1 to 0.9, and `.` is a rest.
- **Sidechain triggers:** hits marked `'kick'` go on the kick bus and trigger the sidechain. Hits marked `'duck'` (a snare that should pump too) also trigger it but stay on their own bus.
- **Buses:** `kick`, `drums`, `tops`, `sub`, `bass`, `music`, `lead`, `vox`, `fx`, `amb`, and the sends `mrev` (music reverb), `vrev` and `vdly` (vocal reverb and delay).
- **Vocals:** `s.vocal(beat, (audio, lead), gain, pan, verb, dly, bus='vox', processed=True)` puts the
  clip's first sound (`lead` seconds in) on the beat. In practice, use Cultured's `say`, `sung_line`, `gang`
  and `tag` (SKILL.md).

## Mix config

`render()` merges each song's config over `BASE`, and `studio.mixdown` processes every bus, sets it to its
loudness while it plays, adds the returns and masters:

```python
cfg = dict(levels=dict(kick=-13.5, drums=-18.5, tops=-25.0, bass=-16.0, music=-20.0, lead=-20.5, vox=-11.5, fx=-24.0),
           sc=dict(depth=4.0, release=0.12, buses=dict(bass=0.8, music=0.5, mverb=0.5)),    # the kick's pump
           duck=dict(depth=2.5, lo=900, hi=5000),            # the music gives way only where the voice lives
           verb=dict(seconds=1.6, pre=0.02, rel=-13, eq=(('hp', 300), ('lp', 7000))),       # vocal reverb
           dly=dict(beats=0.75, fb=0.35, rel=-16, eq=(('hp', 500), ('lp', 5000))),          # dotted-eighth delay
           master=dict(lufs=-9.0, clip_db=2.5, target=dict(sub=4.0, bass=4.0, lowmid=-0.5, upmid=-3.5, air=-7.0)))
```

`master_chain` does these in order:

1. a high-pass;
2. mono below `mono_hz` (110 Hz);
3. broad tonal moves toward `target` (band levels against 500 Hz to 2 kHz, at most 2.5 dB each);
4. glue compression;
5. a 4x-oversampled soft clipper (`clip_db`);
6. a true-peak-safe limiter to `lufs` at -1 dBTP.

To tune a mix without re-rendering:

1. Render one song with `NLB_STEMS=<dir>` set. Its post-fader buses are written straight into `<dir>`, so give each song its own folder, or the next song overwrites them.
2. Run `python3 -I tools/remix.py <dir> <song> '{"gain": {"tops": -2}, "master": {"lufs": -9}}'`. It prints which bus owns each band and what the master did.

## Genre recipes and the numbers that shipped

**Never Looked Better: dance, her hooks.** Every master is at -1 dBTP or lower, and the low end is mono.

| Song | Genre | BPM | Master | Signature |
|---|---|---|---|---|
| Out of Office | tech house | 126 | -8.0 LUFS | tuned kick (sub, knock and click layers), mid bass over a sine sub, swung hats |
| Golden Hour | moombahton | 105, swing 55% | -8.5 | dembow groove, a gliding lead, Bm G D A |
| Plus One | UK garage / bassline | 132, swing 58% | -8.0 | organ bassline over a legato sub; a two-step groove that switches to four to the floor |
| Can't Hear You | drum & bass | 174 | -7.8 | a reese with a moving notch |
| Bite Size | dubstep (heavy) | 140, F minor | -7.8 | the /drop engine: half-time drums, wobble, growl and screech basses answering each other |
| Don't Let It End | acid techno | 130 | -7.8 | a 303-style line with slides and accents, a filter that moves over the song, a rumble |
| Say It Back | 2-step | 140, swing 57% | -9.0 | ninth chords (D♭maj9 B♭m9 G♭maj9 A♭), swung two-step drums, a dawn ambience |

Album 1's research notes are in `assets/never-looked-better/src/research/`: mix and master, drum & bass,
moombahton and UK garage/2-step, tech house and acid.

**Red Eye: hip-hop, every song at 98 BPM, masters at -8.0 LUFS, about 1:41 each (Queso 2:20).** The base
every song shares:

- a layered stadium kit;
- a sliding 808;
- timpani into the drops;
- horn stabs, strings, and a choir under the second drop;
- stadium claps at the end.

Each song has its own signature on top:

| Song | Lane | Key | Signature |
|---|---|---|---|
| Wheels Up | G-funk | E♭ minor | whining mono lead with portamento and late vibrato, talkbox hook, Rhodes |
| Lifted | stadium anthem | C minor | octave piano stabs; *How high? LIFTED!* answered by a real crowd, half and then all of it |
| Queso | reggaeton | D minor | dembow (kick every beat, snare on the 3-3-2), guiro, congas, timbale fills, a sad echoing pluck, Spanish ad-libs |
| Red Eye Lit | chipmunk soul | B♭ major | her line pitched up 5 semitones as the loop, horns |
| Final Approach | the fire one | E♭ major | sliding 808, stadium drums, timpani, horns, choir, a roll call of 33 US cities |

**Life Is a Fondue (single):** Red Eye's fire at 98 BPM on F minor, D♭, A♭, E♭ (the last hook up a tone),
master -8.0 LUFS, voice bus -11.0. The Alpine parts are in `assets/fondue/src/alpine.py`: `cowbell`, `alphorn`, and
the fondue sounds as instruments (`bed` loops the bubbling pot, `hits` cuts the forks into single clinks).
Custom buses `foley` (-19) and `bells` (-25) get their own levels. `s.tape_stop` stops the music for the
dropped bread.

**Cultured: one genre per cheese, about 2:00 to 2:23.**

| Song | Genre | BPM, key | Master | Voice bus | Signature |
|---|---|---|---|---|---|
| Parmigiano | Italian folk waltz, 3/4 | 138, C (last chorus D) | -11.0 | -14.0 | musette accordion, mandolin tremolo, oom-pah-pah (stradella), tambourine, the village singing |
| Roquefort | dark chanson, swung | 84, D minor | -12.0 | -14.0 | upright bass, brushes, piano, muted trumpet, cave drips, a cave room |
| Époisses | slow-burn funk | 96, E minor | -9.5 | -11.5 | slap bass, wah guitar, horn stabs, raps, a high hook |
| Burrata | Italo disco | 120, A minor | -9.0 | -11.5 | octave bass, Linn-style drums and claps, poly stabs and pads, an arpeggio, Simmons toms, a vocoder, a riff on `glide_line` |
| Mimolette | new wave | 152, A major | -9.5 | -11.5 | jittery muted guitar, combo organ, picked bass, a gang of five voices, a deadpan robot |

- **The voice over the band** measured +1.4 to +2.2 dB. The acoustic songs are mastered quieter (-11 and
  -12) to keep their dynamics.
- **Sidechain:** the acoustic genres have none (`sc depth 0`), and the dance genres have 4 dB with a
  release of about 0.12 s.

## Crowds, gangs and stacks

- **Crowd** (`hiphop.crowd(clips, n, seed, late=0.035, men, far, width, room)`): every take of a shout
  becomes its own person in a crowd, with:
  - their own pitch;
  - a man or a woman (`men` is the share of men);
  - their own distance and side;
  - a slight lateness;
  - then a slap off the stands and a hall.

  Settings used:
  - Red Eye's stadium used about forty voices. Lifted answers first with a smaller crowd further back at
    half the level, then the whole stadium at full.
  - Cultured's gang used `n=18, men=0.15, far=0.5, room=0.35`.
- **Cheering:** `roar(seconds, seed, whoas)`.
- **Ad-lib stack** (`stack`, `hype`):
  - Use crew A twice and crew B twice, panned wide, with her in the middle and a copy an octave down for weight.
  - Cut each clip tight to its first transient, saturate it, compress it hard and high-pass it at 150 Hz.
  - Add a slapback, and throw a dotted-eighth echo on the last word.
- **The producer tag:** her whispered *Queso... Shower.* opens every track, from Red Eye's take
  `her_00_tag.0`, using `tag()` in Cultured.

## Builds and drops

Hip-hop drops come from taking things away and slamming them back. Red Eye's 40-bar frame:

| Bars | Section | What happens |
|---|---|---|
| 0 | Tag | the producer tag |
| 1-4 | Build 1 | a countdown, a stutter, timpani rolling in; the last beat empty except one shout |
| 5-12 | Drop 1 | everything at once: the kit, the 808, the signature, the hook with its answers |
| 13-16 | Groove | the signature's moment, ad-libs in the gaps |
| 17-20 | Break | drums out: chords, strings or choir, her voice in a big room |
| 21-24 | Build 2 | bigger: the build again, the roll, the riser, the gap |
| 25-32 | Drop 2 | the hook with the choir and strings under it |
| 33-36 | Escalation | double-time hats, offbeat horn stabs, chants stacked, stadium claps |
| 37-38 | Outro | no kick: the signature alone |
| 39 | Sign-off | the last hit, the last shout, the crowd |

Cultured's songs follow their genres instead: verses that walk a process step by step, a chorus that
repeats the hook, one true story in the bridge, and a joke after a stop. Plan every song as a bar map before
writing notes (`P_MAP`, `I_MAP` and so on in `songs.py`), then check the render against the map with
`scripts/sections.py`.

## Practical notes

- **Write each stage's level in its function,** with a `g` gain argument (`drums(bar0, bars, g)`), so a
  section can be thinned without new code.
- **Keep a bar of space around a spoken joke.** When lines collide, add bars instead of squeezing speech.
  Fixes that worked:
  - Burrata's bridge grew to 10 bars.
  - Mimolette's facts section grew to 18 bars.
  - Époisses' verses became 6 bars, so the rap lines land every 6 beats.
- **Render one song at a time** while iterating: `songs.py OUT 4`. A full EP takes a few minutes.

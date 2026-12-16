# Queso Shower: Red Eye

**LAX to JFK in one night.** The last set in L.A., a red-eye across the country, the
first light over New York. West Coast on the way out, East Coast on the way in: the
album travels the line between the two production traditions it comes from.

Album one told one weekend, Friday 5:59 pm to Saturday 6:10 am. Album two is one flight,
11:55 pm Pacific to 8:20 am Eastern, and every track has its time and place.

| # | Title | When · where | Lane | BPM · key |
|---|---|---|---|---|
| 1 | Wheels Up | Thu 11:55 pm PT · LAX, gate 54 | G-funk | 94 · E♭ minor |
| 2 | Map of Lights | 12:20 am PT · climbing out over L.A. | Late-90s West Coast: piano, strings, hard snare | 92 · A minor |
| 3 | Altitude | 1:05 am PT · thirty thousand feet | West Coast stadium anthem: talkbox, piano stabs, claps | 100 · C minor |
| 4 | Seatbelt Sign | 2:10 am MT · over the Rockies | Interlude: the captain | 96 · D minor |
| 5 | Turbulence | 2:40 am MT · over the Rockies | Beat switch: West bounce → East boom bap | 96 · D minor |
| 6 | Closest Thing | 3:30 am CT · over the plains | Soulful slow jam: Rhodes, strings | 84 · A♭ major |
| 7 | Red Eye | 5:20 am ET · over Ohio | Chipmunk soul: her line sped up as the loop | 95 · B♭ major |
| 8 | Final Approach | 6:50 am ET · descending over the river | Triumphant horns, stadium drums | 98 · E♭ major |
| 9 | Wheels Down | 7:58 am ET · JFK | Landing anthem: boom bap, horns, a crowd chant | 90 · F minor |
| 10 | Baggage Claim | 8:20 am ET · carousel five | Outro: a jazzy loop and the announcement | 88 · F minor |

Eight songs and two short interludes, about 2:15-2:40 each, around 23 minutes. The
lyrics, the ad-lib bank and the cost of every line are in [LYRICS.md](LYRICS.md),
printed from [vocals.json](vocals.json), which is also what the generator reads.

---

## How we're making it: no Suno, our own music, her voice

Same method as *Never Looked Better*: the music is written in code, note by note; ElevenLabs
voices the words; we cut, tune and place every word on the beat. No song generator, no
samples. What changes is the brief: **hooks and ad-libs that hit hard, built around
builds and drops**, rather than sung toplines over dance music.

From the two references:

- **[claude-ai-music-skills](https://github.com/bitwize-music-studio/claude-ai-music-skills)**
  (its Suno parts left out): the order of work and its gates. Concept first; lyrics written
  and checked before anything is generated (its 13-point check: repeated end words, stress on
  the strong beats, pronunciation, point of view, section lengths, verse-chorus echo); a
  plagiarism search of the distinctive lines; a pronunciation table; an explicit flag; no
  real artists' names anywhere; then a go/no-go gate before spending credits. Its genre notes
  for G-funk, boom bap and the two coasts are where the tempos and conventions below start.
- **[monody: Claude Skills for music production](https://monody.ai/blog/claude-skills-for-music-production)**:
  plan each song as a bar-by-bar arrangement map, what enters and leaves in which bar, so the
  builds and drops are designed before a note is written, then check the finished song against
  the map. It also lists an ElevenLabs music skill that writes whole songs; we're not using it,
  for the same reason we're not using Suno.

## The productions it draws on, and the line we don't cross

We take the **craft** of the records these artists made with their producers, never the records.
No samples, no interpolations, no famous riffs re-played, no real voices, no names.

| Lineage | What we take | Where |
|---|---|---|
| Early-90s West Coast (G-funk) | 85-100 BPM bounce; a high, whining mono synth lead with portamento slides and late vibrato; round sliding synth bass; Rhodes; claps layered on the snare; a talkbox carrying the hook; stacked female backing vocals; lush, polished, bass-heavy mixes for a car | Wheels Up, Altitude, Turbulence (drop 1) |
| Late-90s West Coast | Sparse and hard: a dry, cracking snare; a stark piano figure doubled in octaves (our own, minor key); staccato strings; very deep low end; crisp hats; drops made by pulling everything out | Map of Lights, Altitude |
| Mid-90s West Coast anthems and slow jams | Stadium-size hooks with crowd answers; and the tender side: Rhodes, strings, a sung hook about someone far away | Altitude, Closest Thing |
| Early-2000s East Coast ("chipmunk soul") | A vocal line sped up so it sounds like a soul record pitched up, chopped and looped, half-bar loops to extend phrases; hard, swung drums; horn stabs; triumphant horn intros | Red Eye, Final Approach, Wheels Down |
| 90s East Coast boom bap | Dusty swung drums (kick "boom", snare "bap" on 2 and 4), a jazzy loop, vinyl texture, a scratched hook | Turbulence (drop 2), Wheels Down, Baggage Claim |

## Making the vocals hit

ElevenLabs gives us spoken lines with a delivery set by tags (`[shouts]`, `[whispers]`,
`[laughs]`). What makes them hit is what happens after:

- **Ad-libs:** cut tight to the first transient, saturated, compressed hard, high-passed at
  150 Hz. Every shout is a stack: crew A twice and crew B twice, panned wide, with her in the
  middle and a copy an octave down for weight. Placed on the grid by their onset, with a
  slapback, and a dotted-eighth echo thrown on the last word.
- **The producer tag:** her whispered *Queso... Shower.* opens every track; *Say cheese!* is
  shouted and scratched on drops. A signature, the way producers' tags are.
- **Talkbox:** we build a vocoder: her spoken line shapes a synth that plays the melody, so a
  spoken voice comes out singing, the G-funk way. No singer needed.
- **Chipmunk soul:** her sung line pitched up five semitones without keeping the formants (that
  is the sound), filtered like vinyl, chopped by syllable and looped as the beat.
- **Sung hooks:** tuned to the melody, as on the first album. Each melodic hook also gets one
  take with a `[sings]` tag to compare.
- **Bars:** the one spoken verse (Closest Thing) is placed word by word on the beat.

## Builds and drops

Hip-hop drops come from taking things away, then slamming them back. Every song uses the same
frame, and each picks its own devices:

| Bars | Section | What happens |
|---|---|---|
| 1-4 | Tag and intro | The producer tag; the loop filtered; an intro line |
| 5-8 | Build 1 | Snare roll in eighths, then sixteenths, then thirty-seconds; a riser; the chant or countdown; the last half bar empty except one shout |
| 9-16 | Drop 1 | Everything at once: drums, bass, the signature instrument, the hook with its answers |
| 17-24 | Groove | The signature instrument's moment (whine lead, talkbox, horns, chops); ad-libs in the gaps |
| 25-32 | Break | Drums out: chords, talkbox or chop alone; a whisper or the bars |
| 33-36 | Build 2 | Bigger: a stuttered chant, a tape stop or rewind, the filter closing |
| 37-52 | Drop 2 | The hook twice, with a new layer or a beat switch; an ad-lib every fourth bar |
| 53-56 | Outro | Stripped back, the tag scratched, ends on a hit |

56 bars is 2:23 at 94 BPM. The devices, per song:

| Song | Drop 1 | Drop 2 |
|---|---|---|
| Wheels Up | Captain, countdown, half bar of silence, *Wheels up!* | Rewind into *Lift off!*, talkbox doubles the hook |
| Map of Lights | Piano alone, *Look. Look. Look down.*, then the snare | Strings and octave bass join |
| Altitude | *Up! Up! Up!* accelerating, *How high?*, silence, *ALTITUDE!* | Claps double, the talkbox answers the chant |
| Turbulence | Alarm tone, *Brace.* ×3, *Hold on!*, West bounce | **Beat switch:** *Masks down!*, tape stop, East boom bap |
| Closest Thing | Strings swell, *Still here...*, the drums come in soft | Her harmony a third above, the bars in the break |
| Red Eye | The chop stutters *red, red, red*, *Still up!* | Horns join the chop |
| Final Approach | Captain, *Final approach* ×2, *Coming in—*, silence, *HOT!* | Full horn section |
| Wheels Down | *Wheels down!* ×2 over doubling claps, *TOUCHDOWN!* | West/East call and answer |

## Voices

| Voice | Who | Used for |
|---|---|---|
| Her | The act's hook singer, the Bite Size voice (already in your account) | Hooks, whispers, the producer tag, the bars |
| Crew A | A raspy, loud female hype voice, from the voice library | Shouts and chants |
| Crew B | A bright, sharp female voice | Doubles and answers, so a stack sounds like a crowd |
| The Captain | A calm, dry female pilot voice | The skits and announcements |

All-female, like the first album, so the act keeps one sound across lanes. The crews and the
captain were designed (three women per design), and the rasp-iest LA voice, the brightest New
York voice and the steadiest captain are saved to the account, so new lines keep the same women.

## Credits

About **7,800** credits for every take of every line, **9,700** with a 25% allowance for
retakes: a quarter of the 38,000 you have. Breakdown in [LYRICS.md](LYRICS.md#budget).

In this order, so nothing is wasted:

1. **Audition** the crew and captain voices: about 200 credits.
2. **Pilot:** the producer tags, the ad-lib bank and all of Wheels Up: about 1,800 credits.
   I build Wheels Up in full and you listen before anything else is generated.
3. **The rest** of the album: about 5,800 credits, then retakes only where a line doesn't land.

## Before generating: the gate

| Check | Status |
|---|---|
| Lyrics written and reviewed (rhyme, stress, point of view, section length, echo) | Done; see LYRICS.md |
| Plagiarism search of the distinctive lines and titles | Done. Five titles that clashed with well-known songs were renamed, and one image close to an existing title was rewritten; the hooks matched nothing |
| Pronunciation | *Queso* spelled *Kay-so* for the voice; times spelled out; *L.A.* with stops |
| Explicit | **Explicit**: profanity where it hits, never slurs. Every explicit line keeps its clean version in vocals.json, so radio, TikTok and booking edits come from the same sessions |
| No real artists, labels or places tied to them | Checked by `sheet.py` on every line |
| Voices picked | Waiting for the audition |
| Rights | Depends on your ElevenLabs plan (below) |

**Rights:** audio made on the free plan can't be used commercially and must credit
elevenlabs.io. If those 38,000 credits come from a paid plan, everything generated now can be
used commercially and released without the credit. Upgrading later doesn't change audio
already made.

## Then the build

The engine from the first album, extended for hip-hop: swung drums with
layered kick, snare and clap; the whining portamento lead; sliding synth bass and 808; Rhodes;
octave piano; strings; a horn section; the vocoder talkbox; the chipmunk-soul chopper;
scratches; tape stops and rewinds; vinyl texture. Mixed for the genre, with the drums and
vocals forward, the low end mono, and mastered around -9 LUFS, then the same SoundCloud bundle,
art and launch as *Never Looked Better*.

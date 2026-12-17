# Queso Shower: Red Eye

**LAX to JFK in one night.** The last set in L.A., a red-eye across the country, the
first light over New York. West Coast on the way out, East Coast on the way in: the
album travels the line between the two production traditions it comes from.

Album one told one weekend, Friday 5:59 pm to Saturday 6:10 am. Album two is one flight,
11:55 pm Pacific to 8:20 am Eastern, and every track has its time and place.

| # | Title | When · where | Lane | BPM · key |
|---|---|---|---|---|
| 1 | Wheels Up | Thu 11:55 pm PT · LAX, gate 54 | G-funk on fire: whine lead, talkbox, Rhodes over the stadium kit and 808 | 98 · E♭ minor |
| 2 | Lifted | 1:05 am PT · thirty thousand feet | Stadium anthem: piano stabs, *How high? LIFTED!*, a real crowd answering, half then all | 98 · C minor |
| 3 | Queso | 2:40 am MT · over the Rockies | Reggaeton on fire: a love song to cheese; dembow, guiro, timbales, a sad pluck, then the stadium on top | 98 · D minor |
| 4 | Red Eye Lit | 5:20 am ET · over Ohio | Chipmunk soul: her line sped up as the loop, horns | 98 · B♭ major |
| 5 | Final Approach | 6:50 am ET · descending over the river | The fire one the others are built on: sliding 808, stadium drums, timpani, horns, choir | 98 · E♭ major |

Five songs: four at 1:41, and Queso at 2:20, the one allowed to run long so it can name 34 cheeses (its
eight-bar cheese verse and a twelve-bar world tour). All five run at Final Approach's 98 BPM on its sound (a layered stadium kit, a sliding 808, timpani
into the drops, horn stabs, strings, a choir under the second drop, stadium claps at the end), each with its
own signature on top. Queso replaced Turb. Map of Lights, Closest Thing and Wheels Down were cut earlier, along
with the two interludes; their lines, and Turb's, stay in vocals.json, marked cut.

**Queso** is the act's own song: a love song to cheese, in English and Spanish, on a reggaeton beat. The
hook: *Queso, queso, aged in the dark / the longer you wait, the softer the heart / blue in your veins and stars
in your eyes / queso, queso, stay with me tonight.* The verse is one cheese a line, each for what makes it
beautiful: Parmigiano's crunchy crystals, Roquefort's breathing caves, Manchego's braided rind, Oaxaca wound
like yarn, Époisses that stinks like hell. In the break, Abuela's cheese with guava, which Brazil calls Romeo
and Juliet; before the last drop, the holes in a Swiss are called eyes, and one without them is called blind.
After the last drop, *around the world!*: a world tour, she names a cheese and the crowd shouts where it's from,
a pair every three beats so they roll across the bar lines against the dembow (queso fresco, ¡México!; queso
del país, ¡Puerto Rico!; coalho, Brasil; wara, Nigeria; domiati, Egypt; halloumi, Cyprus; feta, Greece;
raclette, Switzerland; oscypek, Poland; brunost, Norway; sulguni, Georgia; paneer, India; chhurpi, Nepal;
rubing, China; kesong puti, Philippines; Monterey Jack, California). The escalation is a roll call of twelve
more with the crowd answering *KAY-SO!*, and it ends on *some things only get better in the dark*, at 2:40 am
over the Rockies. Then the sign-off it was always heading for: *Say cheese, motherfuckers!* (*Say cheese,
everybody!* in the clean edit, which the TikTok video uses). 34 cheeses from 20 countries on 5 continents.

**The music video** (`video/`) teaches every one of them as she sings it: a sticker drawn in code, its flag,
its milk and one fact, the world tour lighting up a map, a counter running to 34. Drawn frame by frame from
the song's own timeline, so every word and card lands on the beat.

**Final Approach** names every major US city, west to east as the plane flies: L.A. to O.K.C. one a beat in
the groove, Minneapolis to Boston in the escalation, then *Hello, New York* to land. Thirty-three cities: all
of the 25 largest, plus Portland, Minneapolis, New Orleans, Memphis, Detroit, Atlanta, Miami and Baltimore.

**The crowd.** Every chant is real fans, not a gang vocal: forty voices built from every take of the line,
each its own person (its own pitch, a man or a woman, its own distance and side, and a little late, the way
people are), then a slap off the stands, a big hall and a cheer. In Lifted the fans answer in pairs: a
smaller crowd further back at half the level, then the whole stadium at full. Explicit, with
every explicit line's clean version kept for radio edits.

The lyrics, the ad-lib bank and the cost of every line are in [LYRICS.md](LYRICS.md),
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
| Early-90s West Coast (G-funk) | 85-100 BPM bounce; a high, whining mono synth lead with portamento slides and late vibrato; round sliding synth bass; Rhodes; claps layered on the snare; a talkbox carrying the hook; stacked female backing vocals; lush, polished, bass-heavy mixes for a car | Wheels Up |
| Late-90s West Coast | Sparse and hard: a dry, cracking snare; a stark piano figure doubled in octaves (our own, minor key); staccato strings; very deep low end; crisp hats; drops made by pulling everything out | Lifted (piano stabs), Final Approach (the riff), the stadium kit under all five |
| Mid-90s West Coast anthems and slow jams | Stadium-size hooks with crowd answers; and the tender side: Rhodes, strings, a sung hook about someone far away | Lifted |
| Early-2000s East Coast ("chipmunk soul") | A vocal line sped up so it sounds like a soul record pitched up, chopped and looped, half-bar loops to extend phrases; hard, swung drums; horn stabs; triumphant horn intros | Red Eye Lit, Final Approach (horns) |
| 90s East Coast boom bap | Dusty swung drums (kick "boom", snare "bap" on 2 and 4), a jazzy loop, vinyl texture, a scratched hook | The roots of the East half; no song in this lane since Turb was cut |
| 2010s-20s Puerto Rican reggaeton and Latin trap | The dembow (kick on every beat, the snare on the 3-3-2), a short rhythmic 808 that locks to it, guiro, congas, timbale fills at the ends of phrases, sad plucked chords drenched in echo, a heavily tuned low vocal, Spanish ad-libs | Queso; congas, guiro and timbales in Lifted's groove; timbale fills into the outros of Lifted, Red Eye Lit and Wheels Up; *¡Wepa!* in Red Eye Lit |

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
| 0 | Tag | The producer tag |
| 1-4 | Build 1 | The song's build: a countdown, a stutter, the captain; timpani rolling in; the last beat empty except one shout |
| 5-12 | Drop 1 | Everything at once: the stadium kit, the 808, the signature, the hook with its answers |
| 13-16 | Groove | The signature's moment; ad-libs in the gaps; KAY-SO! |
| 17-20 | Break | Drums out: the down. Chords, strings or choir, her voice in a big room |
| 21-24 | Build 2 | Bigger: the build again, the roll, the riser, the gap |
| 25-32 | Drop 2 | The hook with the choir and strings under it |
| 33-36 | Escalation | Double-time hats, offbeat horn stabs, the chants stacked, stadium claps |
| 37-38 | Outro | No kick: the signature alone |
| 39 | Sign-off | The last hit, "Say cheese, motherfuckers!", then the crowd's "KAY-SO!" |

40 bars is 1:38 at 98 BPM, 1:41 with the tail; nothing plays twice that doesn't have to. Queso alone runs 56: its groove is the eight-bar cheese verse, then a twelve-bar world tour before its
four-bar roll call. The devices, per song:

| Song | Build 1 into drop 1 | Build 2 into drop 2 |
|---|---|---|
| Wheels Up | Captain, countdown over timpani, a beat of nothing, *Wheels up!* | The countdown again, faster, *Lift off!*; the choir under the hook |
| Lifted | *Up! Up! Up!* accelerating, *How high?*, the gap, a small crowd's *Lifted!* | The same; then the whole stadium answers |
| Queso | The captain announces the cheese cart, *KAY-SO* stuttering, the gap, the crowd's *KAY-SO!* | Her whisper (*the holes in the Swiss are called eyes; without them, it's blind*), timpani, the gap, the crowd |
| Red Eye Lit | The chop stutters *red, red, red*, *Red eye lit!* | Horns join the chop, the chants stack |
| Final Approach | Captain, horns rising, *HOT* stuttering, *Coming in—*, silence, *HOT!* | *Brace for impact!*, timpani, the gap, everything with the choir |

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

**Spent so far:** about 2,700 credits of the 38,000: the teasers about 980 (plus the voice designs), the
explicit lines 1,104, the renamed songs' shouts 250, round three (Queso, the city roll call, the Spanish
hype) **350**, and round four (Queso's world tour, two more cheeses, the clean lines for TikTok) **147**:
about 2,850 in all.

Round three cost a third of the round before it for twice the lines, from what the research turned up:

- **Eleven v4 Turbo is half the credits per character** of v4, with the same expressive delivery (the
  account's model list says so: a 0.5 multiplier). Only the sung hook used v4; every shout, skit, spoken
  verse and roll call used Turbo.
- **Tags are billed as characters,** so each line gets one, and lists carry one tag for the whole list.
- **One take of each line.** Doubles, stacks and crowds are made from the takes; the crowd's *KAY-SO!*,
  *Say cheese!* and the sign-off came from the bank, already paid for. The Lifted fix cost nothing.
- **One request per voice,** every line its own paragraph, so the timestamps cut it into single shouts.
- Free regenerations exist only on the website, not the API, so every request is planned to land once.

The original estimate, for reference: about **7,800** credits for every take of every line, **9,700** with a 25% allowance for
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

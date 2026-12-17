---
name: music-studio
description: Makes Queso Shower music in this repo. The songs, EPs and albums are written in code, with no samples and no song generator, and ElevenLabs supplies the voices and sound effects. Use it to write or produce a new song, EP or album; write or fact-check lyrics; design a voice, generate vocals or estimate ElevenLabs credits; make spoken text to speech sing a melody (forced alignment, guides, Voice Changer singing mode); arrange, mix, master or check a track (loudness, clicks, overlapping lines, vocal level); export tagged MP3s; make an animated music or lyric video synced to a song for TikTok, Reels or Shorts; or write captions and posting notes. It holds the order of work, the credit rules, the commands, the QA targets and the mistakes already made on Never Looked Better, Red Eye and Cultured.
---

# Music studio: Queso Shower

Queso Shower is the act: quesoshower.com, and @quesoshower on SoundCloud, Instagram and TikTok. Its music
is made in this repo, all in code. Every drum, synth, string and room is synthesized in Python, and
ElevenLabs supplies the voices and, when a song needs a real-world sound, sound effects. Four releases are
finished. Start the next one by copying the newest.

| Release | Folder | What it added |
|---|---|---|
| Never Looked Better (album 1) | `assets/never-looked-better` | The studio: a groovebox, the mix and master chain, seven dance genres, release files and a SoundCloud bundle |
| Red Eye (album 2) | `assets/red-eye` | Hip-hop at 98 BPM: ad-lib stacks, real-sounding crowds, a vocoder used as a talkbox, chipmunk soul, explicit and clean edits, Queso's TikTok music video |
| Cultured (EP) | `assets/cultured` | Real singing from spoken takes, folk, chanson, funk, Italo disco and new wave, a duet, a gang of shouters, Burrata's TikTok video |
| Life Is a Fondue (single) | `assets/fondue` | ElevenLabs sound effects woven into the beat, raps with their pauses trimmed instead of sped up, an Alpine twist on Red Eye's fire |

Also in the repo: `app/drop`, which is Bite Size (track 5 of album 1) played live in the browser, and
`assets/queso-shower`, which holds the identity kit, the launch posts and the landing page.

Read the reference file each step needs:

- [reference/voices.md](reference/voices.md): ElevenLabs calls, costs, the voice roster, tags, pronunciation and designing voices
- [reference/singing.md](reference/singing.md): how a spoken take is made to sing
- [reference/engine.md](reference/engine.md): the code map, instruments, arrangement patterns, mix settings and recipes per genre
- [reference/video.md](reference/video.md): music videos for TikTok, Reels and Shorts, and how to post them
- [reference/catalog.md](reference/catalog.md): every release, its files and credits, the brand, and what the user liked and cut

## Ground rules

- **The music is code and the voices are ElevenLabs.** Don't use Suno, Eleven Music, any other song
  generator or any samples. Use ElevenLabs for voices (text to speech, dialogue, voice design, Voice Changer,
  forced alignment, speech to text) and for sound effects when a song needs a real-world sound. The fondue
  single's seven (a match, a bubbling pot, forks, a cheese pull, a plop, a scrape, friends at a table) cost
  185 credits in all.
- **The API key:** the network proxy adds it to every request to api.elevenlabs.io, so `api.py` sends
  `xi-api-key: proxy-injected`.
  - Never open, print or cat `.env`.
  - Never ask for a key in chat, and never accept one pasted there.
  - Never write a key into code.
  - To check the key, run `npx -y @elevenlabs/cli@latest onboard check`.
  - The key can't read the account's balance, so ask the user for it.
- **Credits are the budget.** Before anything that costs credits:
  - Run the dry run and tell the user the count and the estimate.
  - Send each request once. The scripts skip any file that already exists, so delete nothing to "try again".
  - Fix a weak take in code instead of paying for another.
  - Keep a credits table in the project's README.
  - Generating what the user asked for is fine. Generating speech only to test something needs the user's yes first.
- **Everything is original.**
  - No real artists' names in lyrics, titles or metadata.
  - No samples, interpolations or famous riffs played again.
  - No clones of real people's voices: use designed voices or voices from the library.
- **Explicit lines need a clean twin.** Swearing is allowed only with a clean version of every such line, and
  videos use the clean edit. Never use slurs.
- **Facts are checked.** Every fact sung or said has a source, and the sources go in the README.
- **Privacy:** the act's materials never name or link the owner or their personal blog.
- **Housekeeping:**
  - Downloads (npm packages for maps, fonts) go in the scratchpad, never in the project.
  - Never run `git clean` or delete untracked files.
  - Stop only the processes you started.

## Order of work

Each step ends with something the user can judge before the next step spends credits.

1. **Brief and research.** Pin down:
   - the concept and its story;
   - one genre lane per track, with its BPM, key, meter and instruments, and who sings it;
   - what the genre's records actually do.

   Put notes for a new genre in the project's `research/`.
2. **Lyrics.** Write them in `vocals.json` and run the lyric check below.
   - Show the user the lyrics and the credit estimate, and go on only when they say yes.
   - For a big release, offer one teaser per hook first, so songs can be cut cheaply. Red Eye made eight teasers, and the user kept five.
3. **Voices.** Reuse the roster in reference/voices.md. Design a new voice only for a new character.
4. **Takes.** Run `burn.py takes --dry`, then `takes`, then `align`, then `cut.py`.
5. **Singing.** Write the melodies and make the guides, checking the pitch numbers `guides.py` prints. Then run `burn.py sing --dry`, then `sing`.
6. **Arrange and mix** in `songs.py`. Render, run the QA checks and repeat. This step is local and free.
7. **Release.**
   - Export the MP3s and print the lyric sheet.
   - Write the README: tracklist, method, credits and sources.
   - Send the MP3s to the user, then commit and push.
8. **Video and posting**, if the user asks: see reference/video.md.

## Starting a project

Create `assets/<project>/` next to the others. The code reaches the shared studio by relative paths, so it
has to sit there.

```
assets/<project>/
  vocals.json   the script: voices, designs, pronunciation, songs and their lines, gang shouts
  src/          copied from the newest project's src (assets/fondue/src), then edited
  vocals/       takes (.mp3, .timing.json, .align.json), index.json, guides/, sung_*.mp3
  video/        one HTML page per video, its data script and its renderer
  README.md     tracklist, how it's made, credits, rebuild steps, sources
  LYRICS.md     printed by src/sheet.py
```

`src/` imports two shared pieces:

- Never Looked Better's studio, from `../../never-looked-better/src/lib`: `gb`, `studio`, `vox` and `vt`, plus its `songs.Full` timeline.
- Red Eye's `hiphop.py`: the crowd, horns, piano, vocoder and drum kits.

In the copy, change:

- every docstring and title;
- the voice-name map in `burn.py save()`, and the stability exception in `takes()`;
- `STS` in `guides.py`;
- `MEL` and `VOICING` in `melodies.py`;
- every arrangement in `songs.py`;
- the album name, track count and `GENRE` map in `export.py`;
- in `sheet.py`: the title, `WHO` (each voice's name on the sheet) and `ORDER` (the order each song plays its lines).

Commit `vocals/` with its MP3s, because they are paid for and can't be made again for free. The guide WAVs
are ignored by git. Renders and exports go in the scratchpad and are sent to the user, not committed.

## vocals.json

```json
{"voices": {"her": {"voice_id": "P5ZLj1i7V9rAqWyeTKpj", "who": "..."}},
 "pronunciation": [["Puglia", "Pool-ya"]],
 "songs": [{"n": 4, "title": "Burrata (Pull Me Apart)", "style": "...", "bpm": 120, "key": "A minor", "meter": "4/4",
   "lines": [
     {"id": "b4.intro", "voice": "marco", "model": "eleven_v4_turbo", "part": "spoken",
      "lines": ["[proudly] Burrata. From Andria, in Pool-ya."], "lyric": ["Burrata. From Andria, in Puglia."], "use": "Intro"},
     {"id": "b4.pre", "voice": "her", "model": "eleven_v4_turbo", "part": "sung",
      "sing": ["Too ear/ly, it tears,", "too late, it breaks,"], "lyric": ["Too early, it tears,", "too late, it breaks,"],
      "use": "Pre-chorus, she sings"}]}],
 "gang": [{"id": "gang.crew_a", "voice": "crew_a", "model": "eleven_v4_turbo", "part": "shouts",
           "lines": ["[shouting] LET THE MITES IN!", "MAKE IT ORANGE!", "MANGIA!"], "lyric": ["LET THE MITES IN!", "MAKE IT ORANGE!", "MANGIA!"]}]}
```

- **Line ids** take the form `<song letter><track number>.<part>`, for example `b4.v1`. `cut.py` names each
  paragraph `<id>.<k>`.
- **`part`** is `spoken`, `sung`, `rapped`, `spoken in time` or `shouts`. Each line also has a `text` (its
  lines joined with ` / `, for reading) and a `use` (where it goes in the song).
- **Spoken lines:** `lines` is what gets sent, one paragraph per line, each with at most one delivery tag.
  Tags are billed as characters. `lyric` is what gets shown.
- **Sung lines:** `sing` marks the syllables with `/` or `-`, one syllable per note of the melody, and
  carries no tags. Write the melody in `melodies.py` with the same number of syllables.
- **Respellings:** spell names the way the voice must say them in the sent text (`Pool-ya`), and keep the
  real spelling in `lyric`. Captions, video text and lyric sheets always use `lyric`. The Queso video once
  showed *KAY-SO* because of this.
- **Gang shouts:** there is one entry per voice, holding every shout; one tag on the first covers the list.
  Every gang voice shouts every gang line once, and the crowd is built from those shouts in code.

**The lyric check**, done before any credits are spent:

- Each sung line's syllable count matches its melody.
- Stressed syllables land on strong beats.
- No end word repeats inside a section unless it's the hook.
- The point of view stays the same.
- Each section fits its bars at the tempo.
- The chorus echoes the verses.
- Every hard name has a respelling.
- Distinctive lines have been searched for, so nothing is copied.
- There are no real artists' names.
- Every explicit line has a clean twin.
- Every fact has a source.
- Every joke has room: a stop in the music before it, or a bar to itself.

## Commands

```sh
cd assets/<project>/src
python3 -I burn.py ../vocals sfx --dry       # sound effects (vocals.json "sfx"): seconds and credits
python3 -I burn.py ../vocals sfx             # each with a set duration: about 10 credits a second
python3 -I burn.py ../vocals design          # new voices only: three previews each
python3 -I burn.py ../vocals save NAME K     # keep preview K in the account; writes its voice_id to vocals.json
python3 -I burn.py ../vocals takes --dry     # requests and characters: credits ≈ 0.2 × characters
python3 -I burn.py ../vocals takes           # one request per voice per song, each line its own paragraph
python3 -I burn.py ../vocals align           # forced alignment: ≈ 0.3 credits a second of audio
python3 -I cut.py ../vocals                  # index.json: where every line and word is
python3 -I guides.py [ids]                   # sung guides in ../vocals/guides, with the pitch error per line
python3 -I burn.py ../vocals sing --dry      # seconds to re-sing: credits ≈ 10 × seconds
python3 -I burn.py ../vocals sing            # Voice Changer v2, singing mode, once per guide
python3 -I songs.py OUT [n ...]              # render, mix, master: OUT/<title>.wav and OUT/<title>.cues.json
python3 -I export.py OUT OUT/mp3             # tagged 320k MP3s, checked at -1 dBTP or lower after decoding
python3 -I sheet.py > ../LYRICS.md
```

The tools need Python 3 with numpy, and ffmpeg with rubberband and soxr. The videos also need Node and
Playwright, which are already installed.

**Credits are about 750 a song.** Cultured's average song had 1,300 characters of lines (260 credits),
45 seconds of singing (450) and its alignment (25); the five songs cost about 3,870 credits in all. The fondue
single cost 723: sound effects 185, takes 294, alignment 33, singing 211.

## Making a line sing

Text to speech can't sing, so a sung line goes through four steps:

1. **The take.** The line is spoken plainly (Turbo, no tag) and force-aligned.
2. **The guide.** `singer.guide` builds it:
   - it finds every syllable, taking the words from the alignment and the vowels from the sound;
   - it stretches each vowel onto its note (WSOLA);
   - it rebuilds the vowel at the note's pitch (cepstral resynthesis);
   - it adds vibrato to the long notes.

   The result is a WAV that sounds like a robot singing, in the right voice and on the right melody.
3. **Voice Changer v2, singing mode,** re-sings the guide in the same voice. The timing comes back unchanged
   (an offset of 0 ms) and the melody holds.
4. **In the mix,** `fix()` pulls each note toward its pitch (strength 0.6 to 0.85, keeping some of the
   singer's own movement), and the vocal chain finishes the sound.

Crowds and robots can use the guide itself and skip step 3, which costs nothing. The parameters and
measurements are in reference/singing.md.

## Arranging and mixing

`songs.py` has one function per song, returning `(song, mix config, title)`:

- **The timeline:** `song(bpm, bars, bpb)`; each section gets `s.section(name, bar)` and `cue(s, beat, 'section', name=...)`.
- **The grid:** `B(bar, beat)` turns a bar and beat into a position.
- **Instruments:** each sound is rendered once through `s._memo(key, make)`, then placed with `s.add(bus, beat, audio, gain, pan)`.
- **Drums:** `s.kit(bar0, bars, parts)` with 16-step patterns.
- **Vocals:**
  - `say()` places a spoken line with its first sound on the beat;
  - `sung_line()` places a sung line on the beat of its first note;
  - `gang()` places a crowd shout;
  - `tag()` places her whispered *Queso... Shower.*, which opens every track.
- **Mix config:**
  - bus levels (the voice at about -11.5 in dance genres);
  - sidechain;
  - the vocal duck, which turns the music down only between 0.9 and 5 kHz;
  - reverb and delay;
  - the master: its LUFS target, clipper and tonal targets.

`render()` writes the WAV and the cues JSON that the videos are drawn from. The recipes and settings are in
reference/engine.md.

## QA before anything is delivered

Nobody here can listen. The numbers stand in for ears until the user hears the result, so run every check
after every render and fix what fails. From `assets/<project>/src`:

```sh
T=../../never-looked-better/src/tools          # album 1's mix tools
S=../../../.claude/skills/music-studio/scripts # this skill's scripts (if the skill was installed elsewhere, its scripts/ folder)
python3 -I $T/mixreport.py OUT/*.wav           # loudness, true peak, PLR, band balance, stereo per band
NLB_STEMS=STEMS4 python3 -I songs.py OUT 4     # one song with its stems: the buses land in STEMS4 itself
python3 -I $T/voxratio.py STEMS4               # the voice against everything else
python3 -I $T/clicks.py STEMS4                 # clicks in the tonal stems
python3 -I $S/sections.py OUT/*.wav            # level per section, and clicks in the mix
python3 -I $S/overlaps.py OUT/*.cues.json      # vocal lines that cover each other
```

| Check | Passes when |
|---|---|
| Loudness, true peak, PLR | at the genre's LUFS target (engine.md); -1 dBTP or lower; mono below about 110 Hz |
| Voice over band | +1.4 to +2.2 dB, so every word is heard |
| Clicks | 0 in the stems and in the mix |
| Level per section | builds rise, drops hit, and no section is quiet by accident |
| Lines that collide | 0. Allowed: lines that start together (a duet, a harmony, a shout on the downbeat), a gang over singing or over its own last shout, and a sung line's last note ringing up to 0.35 s under the next line |
| Singing pitch | guides: `guides.py` prints the median and p90 cents per line (Cultured's: about 1 cent median, under 10 at p90). Sung results (`singer.pitch_error`): 4 to 16 cents median on Cultured. Look into any line well above that |
| The MP3s | the loudness and true peak `export.py` prints after decoding: -1 dBTP or lower |

The spectrogram is a trap: a thin line near 1.15 kHz in ffmpeg's log-scale `showspectrumpic` is the way it
draws, not a tone. Check it in a linear view before chasing it.

Then send the MP3s and ask the user what to change. Their ears decide.

## Release

- Export with `export.py`, and send the MP3s or MP4s to the user from the scratchpad.
- The project README has:
  - a tracklist table: song, subject, genre, tempo and key, length, who sings;
  - what changed from the brief;
  - how it's made;
  - the credits table;
  - the rebuild commands;
  - the sources;
  - the rights note: ElevenLabs audio can be released commercially on a paid plan, but on the free plan it
    needs credit and can't be used commercially.
- For SoundCloud or stores, follow album 1's bundle: `assets/never-looked-better/src/soundcloud/` has the
  cover and track art (`art.html`, `render.cjs`), the bundler (`bundle.py`: tagged 24-bit FLACs with the art
  embedded, checked bit-identical to the masters) and `UPLOAD.md` (every field to paste, step by step).
- Commit on the session's branch with the session's trailers and push. Make no pull request unless asked.

## Video and posting

Videos are 1080 × 1920 at 30 fps for TikTok, Reels and Shorts:

1. The song's cues feed `video_data.py`, which adds the kick, snare and level for every frame.
2. A page draws `frame(t)`.
3. Playwright renders that page in several pages in parallel.
4. `mux.cjs` keeps the AAC's true peak at -1 dBTP or lower.
5. The upload copy is capped at 3.5 Mbit/s.

What every video needs:

- a hook in the first second;
- every word inside the safe zone (x 120 to 960, y 250 to 1420);
- karaoke captions from the cues;
- a progress bar or counter;
- a recap;
- an end card that loops back to the first frame;
- a question for the comments.

When posting, turn the AI-generated content label on and TikTok's auto captions off. All of it is in
reference/video.md.

## Mistakes already made (each one cost a re-do)

**Timing and alignment**

- **Character timestamps are off.** Text to speech's character timestamps can be a quarter second off, and
  each word's letters are bunched at its start. Use forced alignment for any timing: cutting, captions,
  singing.
- **A 0.005 s hop is 220.5 samples.** Round it with `int(round(hop * SR)) / SR`, or the frames drift
  (0.06 s by 26 s).

**Singing**

- **PSOLA finds no pitch in a gravelly voice** (Nonno). Use `how='resynth'`.
- **A guide came out almost silent, with spikes.** Its resynthesis was not divided by the window's overlap
  gain, and its level was not matched to the take, with the gain clipped to 0.25 to 4. The broken pilot
  cost 124 credits. Check every guide's level before `sing`: a good guide peaks at 0.7 with p99 of |x| from
  0.2 to 0.4.

**Mixing**

- **A very quiet send can come back 100 dB too loud.** `studio.active_db` reads a send like the delay as
  -120 dB and turns it up by 100 dB. Cultured's `songs.py` patches this; keep the patch.
- **`np.random.default_rng` won't take a float seed.** Use `int(seed + m)`.
- **A song came out different when rendered after another in the same run.** Drum jitter, noise and strums
  draw from shared generators (`gb.RNG`, `band.RNG`), so each song must start from the same random state.
  Cultured's `render()` calls `fresh_random()` for this, as album 1 reseeds `gb.RNG` per song. Keep it in a
  copy, or a full-album render won't match the masters you delivered.
- **The dance genres buried the voice.** Set the voice bus to about -11.5 and check the voice-over-band
  number.

**Arrangement**

- **Lines collided.** Give a line its own bar or lengthen the section instead of squeezing speech. Run
  `overlaps.py` after every arrangement change.
- **Rap lines ran past their bar.** Trim the pauses between words instead (`tightened()` in the fondue
  `songs.py`, from the forced alignment): the voice keeps its speed and every line fits its bar.
- **A clip without a fade-in clicked,** and so did a bell whose buffer ended while it still rang. Fade every
  clip in and let every sound decay to nothing; `clicks.py` on the stems finds both.

**Screen text**

- **The video showed a respelling.** Captions and screen text come from `lyric`, never the sent text.

**Video**

- **Problems show up in stills.** Check a still of every scene before the full render: big text spills out
  of the safe zone, labels collide with captions, and props cover faces.
- **The uncapped master was 163 MB.** Cap the upload copy at 3.5 Mbit/s.
- **Chromium needs a font for flags and emoji** (`fonts-noto-color-emoji`), and the pages load Google
  Fonts, so rendering needs the network.

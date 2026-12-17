# Singing: making a spoken take sing

Text to speech speaks, and its `[sings]` tag gives a sing-song voice at whatever pitch it likes. Album 1
tuned spoken takes with PSOLA, which sounds like autotune on speech. Cultured found the way that sounds
sung: build a guide that sings the right notes in the right voice, then have Voice Changer v2 re-sing it.

The code is in `assets/cultured/src`: `singer.py` makes guides, `melodies.py` holds the melodies,
`voices.py` handles takes, guides and sung lines, `guides.py` makes every guide, and `songs.py` has `fix`
and `sung_line`.

## 1. Write the line and its melody

In `vocals.json`, a sung line's `sing` marks the syllables with `/` (or `-` inside a hyphenated word). Each
syllable gets one note:

```json
"sing": ["Eve/ning milk sleeps in the tray to/night,", "cream floats up in the cold moon/light,"]
```

In `melodies.py`, `MEL[id]` is a list of lines written like a lead sheet:

- Each token is `pitch:beats`, one per syllable.
- `r:beats` is a rest.
- `C4:.5+D4:.5` is one syllable over two notes (a melisma).
- Every line starts at its own beat 0, and the song places it.
- Pitches are written at concert pitch, where the tune is.

```python
MEL = {'p1.v1': ['G3:1 C4:.5 D4:.5 E4:1 D4:.5 C4:.5 D4:.5 E4:.5 C4:1', ...]}
```

`VOICING[id] = (melody id, semitones, harmony)` says how a voice sings a melody:

- `'p1.ch': ('p1.ch', -12, None)`: Nonno sings the chorus an octave below where it's written.
- `'e3.hookb': ('e3.hook', -12, None)`: the Baron sings her hook an octave under her.
- `'b4.chm': ('b4.ch', 0, (-2, 9, 'minor'))`: Marco sings her chorus a diatonic third under her, in A minor.
  The tuple is (scale steps, key pitch class, scale).

Two voices on one melody need two sung ids (`b4.ch` her, `b4.chm` Marco), and each costs its own Voice
Changer seconds.

How Cultured's melodies were written:

- **The vowel is on the beat.** `plan()` puts it there.
- **The last word of a line gets the longest note.**
- **The range suits the voice.** Nonno sings an octave below the written tune, and the Baron an octave under her.
- **In a duet's chorus, the second voice sings a diatonic third under the first.**

## 2. The take

Sung lines are sent with the rest of their voice's lines, plainly, with no tag (`burn.py takes`). Then
`burn.py align` force-aligns every take, which costs about 0.3 credits a second. Text to speech's own
character times are not good enough: a word can be off by a quarter second, and its letters are bunched at
its start.

## 3. The guide

`Takes.make_guides(id, beat_s, out_dir, vib_depth=..., tail=0.2, lead=0.18)` builds one WAV per sung id.
Its lines come one after another with a 0.15 s gap. Beside it goes a JSON giving each line's start and lead
and its pitch error, plus `"offset": 0`. For each line:

1. **`syllable_times(x, chars, lyric)`** finds every syllable's start, vowel and end.
   - The words come from the alignment.
   - Inside a word, the vowels come from the sound. A vowel is where the low band (120 Hz to 1 kHz) is
     strong and the hiss band (2.5 to 8 kHz, where s, f, sh and t live) is not.
   - A word of k syllables gets its k most prominent vowel peaks.
   - The consonants between two vowels are shared out by the letters.
2. **`plan(syls, notes, beat_s)`** puts the vowel on the note.
   - The onset consonants come just before the vowel (at most 0.11 s).
   - The coda closes the note (at most 0.12 s).
   - Rests are silent.
3. **`wsola`** stretches the take onto that plan. Consonants keep their own speed, and vowels fill the notes.
4. **`pitch_curve(pl, glide=0.06, vib_depth, vib_hz=5.4, vib_after=0.28)`** draws the target pitch.
   - Notes that touch glide 60 ms into each other.
   - Notes longer than 0.28 s get vibrato.
   - The vibrato depth is set per song in `guides.py STS`: 0.25 for the folk waltz, 0.3 for chanson, 0.15
     for funk, 0.12 for Italo disco.
5. **`resynth(w, f0_hz, hold=...)`** rebuilds every vowel at the target pitch.
   - Each frame's spectral envelope (the cepstrum, lifted at 2.2 ms so only the shape of the mouth is
     left) is played by harmonics up to 8.5 kHz.
   - Consonants and the gaps between notes keep the original sound.
   - Held vowels are forced to be voiced.
   - The alternative, `how='psola'`, moves the voice itself. It is fine on clean voices and loses gravelly
     ones (Nonno's voiced fraction went from 0.385 with PSOLA to 0.83 with resynthesis).

A good guide sounds like a robot singing exactly on pitch. Check every guide before sending:

- **Pitch:** `guides.py` prints the median and p90 cents per line. Cultured's guides were 0.5 to 1 cent
  median and under 10 cents p90.
- **Level:** Cultured's guides peak at 0.70, with p99 of |x| between 0.22 and 0.38 and RMS between 0.06
  and 0.11. A guide with p99 near 0.0005, or with spikes, is broken; don't send it. One was sent, and it
  cost 124 credits. Two causes are known:
  - the resynthesis must be divided by the window's overlap gain (`win.sum()/2`);
  - its level must be matched to the take with the gain clipped to 0.25 to 4.
- **Timing:** syllable times use the frames' real hop, `int(round(0.005 * SR)) / SR`, not 0.005, or they
  drift.

## 4. Voice Changer v2, singing mode

```sh
python3 -I burn.py ../vocals sing --dry    # seconds; credits ≈ 10 × seconds
python3 -I burn.py ../vocals sing          # writes ../vocals/sung_<id>.mp3, seed 7
```

The guide is re-sung in the same voice, as `voice_changer_mode=singing` with `model_id=eleven_voice_changer_v2`.

- **Timing:** it keeps the guide's timing to the sample (the measured offset is 0 ms). `Takes.sung(id, k)`
  cuts line k back out using the guide's JSON.
- **Pitch:** it follows the melody, with 4 to 16 cents median error on Cultured, and it adds a human tone,
  breath and vibrato.
- **Cost:** a chorus that repeats reuses one performance, so sing each part once.

Skip Voice Changer, for free, when the robot is the sound you want:

- **A crowd.** Parmigiano's village women (`p1.chv`) are guides spread into forty voices.
- **A robot.** Mimolette's deadpan robot (`m5.*`) is the guide itself.

Pass `guide=True` to `sung_line` to use the guide.

## 5. In the mix

`sung_line(s, beat, id, k, gain, verb, dly, strength=0.7, shift=0.0, dbl=0.0, guide=False)` places line k so
that its first note lands on `beat`. Then:

- **`fix(y, lead, notes, beat_s, strength)`** pulls each note toward its pitch with PSOLA.
  - `strength` is 0.6 to 0.85: 0.85 is tight, like a pop vocal, and 0.6 keeps more of the singer.
  - Where the voice is more than 1.6 semitones off the note (an octave slip or a scoop), it is left alone.
- **`shift`** moves the line by semitones, as in Parmigiano's last chorus, which goes up a tone.
- **`dbl`** adds a double (`vox.double`: 9 cents, 14 to 21 ms) at that gain.
- **`natural()`** is the vocal chain: a gentle `vox.chain` (air 1.5, presence 1.5, compression 3, drive 1.1,
  high-pass 90 Hz), for people in a room rather than a radio hook. Album 1 and Red Eye use the brighter
  default chain.

`sung_timing()` writes every syllable's and word's time into the cues, from the melody (the singing follows
it exactly). The video's mouths and karaoke lines are drawn from those times.

## Other ways a voice can carry a melody

These are in `assets/red-eye/src/hiphop.py`:

- **Talkbox:** `talkbox(takes, id, midis, beat_s)`. The spoken line shapes a synth that plays the melody,
  through a 28-band vocoder. This is the G-funk sound, and no singer is needed.
- **Vocoder word:** `vocoder(mod, carrier)` plays a spoken word on a chord. Burrata's *BUR·RA·TA* is one.
- **Chipmunk soul:** `chipmunk(x, semis=5)` pitches a sung line up five semitones without keeping the
  formants. Filter it like vinyl, chop it by syllable and loop it.
- **Light autotune:** `vox.autotune(x, key, scale, amount)` or `vox.tune_to_notes`. This is album 1's
  approach, which suits spoken hooks.

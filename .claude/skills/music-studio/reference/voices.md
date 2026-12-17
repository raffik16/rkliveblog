# Voices: ElevenLabs

Every call goes through `api.py` (newest: `assets/fondue/src/api.py`, which adds sound effects), using curl. The network proxy adds the key, so
the header is the literal `xi-api-key: proxy-injected`. Each call's cost comes back in the response's
`character-cost` header, and the wrappers return it. Print it and add it to the ledger.

## The calls

| What | Endpoint | Body | Wrapper | Cost seen |
|---|---|---|---|---|
| Text to speech, with timestamps | `POST /v1/text-to-speech/{voice_id}/with-timestamps?output_format=mp3_44100_128` | JSON `text`, `model_id`, `voice_settings` (`stability`, optional `speed`) | `api.tts(voice, text, model, out_base, stability=0.45)` writes `.mp3` and `.timing.json` | about 0.2 credits a character on `eleven_v4_turbo`, tags included |
| Forced alignment | `POST /v1/forced-alignment` | multipart: `file=@take.mp3`, `text` (tags removed) | `api.align(mp3, text, out_json)` | about 0.3 credits a second of audio |
| Voice Changer, singing | `POST /v1/voice-changer/{voice_id}?output_format=mp3_44100_128` | multipart: `audio=@guide.wav`, `model_id=eleven_voice_changer_v2`, `voice_changer_mode=singing`, `seed`, optional `pitch_shift_semitones` | `api.change(voice, wav, out_mp3, 'singing', seed=7)` | about 10 credits a second |
| Voice design | `POST /v1/text-to-voice/design` | JSON `voice_description`, `text`, `model_id=eleven_ttv_v3`, `auto_generate_text=false` | `api.design(description, text, out_base)` writes three previews | not reported |
| Save a designed voice | `POST /v1/text-to-voice` | JSON `voice_name`, `voice_description` (500 characters at most), `generated_voice_id` | `api.save_voice(...)` returns the `voice_id` | none |
| Sound effect | `POST /v1/sound-generation?output_format=mp3_44100_128` | JSON `text`, `model_id=eleven_text_to_sound_v3`, `duration_seconds` (0.5 to 30), `prompt_influence` (0.6 used), `loop` | `api.sfx(text, out_mp3, seconds, loop)` in `assets/fondue/src/api.py` | 10 credits a second with a set duration (the price list says 40, or 200 a sound without one) |

Send untrusted text to curl with `--form-string`, never `-F`. Only the file fields use `-F`.

The key has no `user_read` permission, so the credit balance can't be read through the API. Ask the user.
At the start of Red Eye the account had 38,000 credits on a promo plan. Red Eye used about 2,850 of them
and Cultured about 3,870.

## Spending less

Red Eye's third round of vocals cost a third of the round before it, for twice the lines. These are the rules
that did it:

- **Use `eleven_v4_turbo` for every take.** Its credit multiplier is half of v4's, and the tags deliver the
  same way.
- **Send one request per voice per song,** with every line its own paragraph (a blank line between). The
  timestamps or the alignment cut it apart (`cut.py`). This also keeps a voice the same from line to line.
- **Tags are billed as characters.** Give each line one tag, and give a list one tag for all of it.
- **Make one take of each line.** Doubles, stacks, crowds and harmonies are made in code from takes already
  paid for. The free regenerations exist only on the website, not the API, so plan every request to land.
- **Send sung lines plainly,** with no tag and no `[sings]`. They are sung later (singing.md), and Voice
  Changer runs once per sung part: a chorus that comes back reuses the same performance.
- **Lock the lyrics first.** Show the user the lyrics and the estimate before any takes. Rewording a line
  after its take costs a new take.

## The roster

The voices are saved in the account. Reuse them: the act keeps one sound, and a saved voice costs no credits
to use again.

| Key | voice_id | Who | Used in |
|---|---|---|---|
| `her` | `P5ZLj1i7V9rAqWyeTKpj` | The act's singer, a designed woman with a French accent, saved as *Bite Size vocal*. Hooks, whispers, the producer tag, chanson, the duet, the deadpan robot. | Never Looked Better, Red Eye, Cultured |
| `crew_a` | `YJDcHRxECpzDeBML3S0l` | Raspy, loud, female: the hype voice. Shouts and chants. | Red Eye, Cultured's gang |
| `crew_b` | `ovs4ZBmFJbTZcEeRvRHn` | Bright, sharp, female. Doubles and answers, so a stack sounds like a crowd. | Red Eye, Cultured's gang |
| `captain` | `y7hOUkSyAdC4Gsz5Qkj5` | Calm, dry, female: a pilot. Skits and announcements. | Red Eye |
| `nonno` | `Y1oE2cmQTqOOmbh6aoUz` | A warm Italian grandfather in his seventies, from Emilia; gravelly. | Cultured 1 (Parmigiano), the gang |
| `marco` | `ygwlkc4xb1zDS4eyZLY2` | A young charmer from Puglia: the Italo disco duet partner. | Cultured 4 (Burrata), the gang |
| `baron` | `bjvsBkrEecVdY5G3zfH7` | A deep, smooth funk frontman. | Cultured 3 (Époisses), the gang |

Album 1 was all female. Red Eye kept it all female. Cultured added three men as characters, because
the songs are stories told by people.

Album 1 used three more ElevenLabs tools:

- **Three one-line characters:** a Scottish receptionist, a South London door person and a woman from
  Madrid. Each is a design preview used as the take itself, without saving the voice.
- **The crowd:** one text-to-dialogue request, seven premade voices and her.
- **The dawn ambience:** a sound effect (`eleven_text_to_sound_v3`).

Album 1's files and their notes are in `assets/never-looked-better/vocals`.

## Delivery tags

These were used and worked on Turbo, most-used first:

`[shouts]` `[shouting]` `[whispers]` `[excited]` `[deadpan]` `[laughs]` `[smooth]` `[smoky]` `[softly]`
`[playful]` `[calm]` `[warmly]` `[proudly]` `[cold]` `[tense]` `[gasps]` `[teasing]` `[sighs]` `[low]`
`[laughs softly]` `[hyped]` `[confident]` `[intense]` `[dry]`

- **Shouts are written in capitals** with an exclamation mark: `[shouting] LET THE MITES IN!`.
- **A joke delivers best as its own short line,** with a tag like `[deadpan]`, `[gasps]` or `[sighs]`, placed after a stop in the music.
- **`stability` is 0.45 by default.** Use 0.55 for flat, robotic delivery (Mimolette's deadpan).

## Pronunciation

The voice reads what it's sent, so respell anything it would get wrong in the sent text. Keep the real
spelling in the line's `lyric`, and record each pair in the script's `pronunciation` list.

| Write | Send |
|---|---|
| Époisses | Ay-pwahss |
| Lacaune | La-cone |
| Puglia | Pool-ya |
| stracciatella | stra-cha-tella |
| Marc (the brandy) | Mar |
| pH | P H |
| FDA | F D A |
| Queso | Kay-so in speech; captions always show Queso |

Letters spoken one at a time are sent with spaces between them. On screen, show the real spelling, never
the respelling. The Queso video showed *KAY-SO* once, and the user caught it.

## Designing a voice

Design a voice only for a new character. The description is a casting note: age, where they're from,
accent, the quality of the voice, and how they talk. Start it with "Perfect audio quality." This is
Nonno's:

> Perfect audio quality. A warm, kind Italian grandfather in his seventies from Emilia, a cheesemaker all his
> life, telling a story to his grandchildren with a thick Italian accent. Rich, gentle, slightly gravelly low
> voice, unhurried, smiling, full of pride.

- **The preview text is the character's real lines,** 200 to 250 characters of them, sung lines included as
  speech. Then the preview shows how the songs will sound.
- **Each design returns three previews.**
  - Send them to the user when the character matters, and let their ear pick.
  - Otherwise judge the pitch range for the age, whether the voice is clean (no hiss or clipping), and how
    the accent comes across.
- **Keep the pick** with `burn.py save NAME K`. It writes the voice_id into `vocals.json`.
- **A gravelly voice sings worse through pitch shifting.** The guide has to rebuild its vowels (singing.md),
  so expect that for old or rough characters.

## Rights

On a paid ElevenLabs plan, the audio can be released commercially. On the free plan it needs attribution
and can't be used commercially. Album 1 was made on the free plan, so every title ends in *(vocals:
elevenlabs.io)* and nothing is sold. Red Eye and Cultured were made on a paid plan. Upgrading later doesn't
clear audio already made. Say which plan in every release's README, and turn on the AI-generated content
label when posting.

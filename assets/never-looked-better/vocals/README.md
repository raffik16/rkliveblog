# Never Looked Better: vocal takes

Source vocals for the album, one take each, made with ElevenLabs (elevenlabs.io). They are not served by
the site; songs copy what they need into `public/` when they are built. Every voice is female and
designed or chosen for this album; none is a copy of a real person's voice.

| File | Voice | Made with |
| --- | --- | --- |
| `her_*.mp3` | Her: the saved "Bite Size vocal" (French accent) | Eleven v4, text to speech with timestamps |
| `her_05_bite_size.mp3` | Her: Bite Size's hook, "Falling in love on the weekend…" | Voice design, preview 2 of 3: the take the saved voice was made from |
| `her_05_bite_size_looked.mp3` | Her: "Love never looked better… with you" | Text to speech with the saved voice |
| `receptionist.mp3` | A deadpan Scottish receptionist in her late fifties | Voice design (eleven_ttv_v3), preview 2 of 3 |
| `door.mp3` | A husky South London woman working the door | Voice design (eleven_ttv_v3), preview 3 of 3 |
| `you.mp3` | A playful Spanish woman from Madrid, shouting over the music | Voice design (eleven_ttv_v3), preview 1 of 3 |
| `crowd.mp3` | Seven premade female voices plus Her, one line each | Eleven v4, text to dialogue with timestamps |
| `sfx_dawn.mp3` | Dawn on a city rooftop, 15 s, seamless loop | eleven_text_to_sound_v3 |

`*.timing.json` holds the timing for each file: character times from text to speech and text to
dialogue (`alignment`, `voice_segments`), or word times from speech to text for the designed voices and the
two Bite Size takes.

Before any commercial release, check the ElevenLabs plan these were made on: audio made on the free
plan is for non-commercial use with credit to ElevenLabs.

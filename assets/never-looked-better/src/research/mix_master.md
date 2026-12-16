# Research: studio mix/master targets (condensed notes)
## Tonal balance
- 772 #1 singles: long-term spectrum ~ -5 dB/oct per-Hz (FFT) 100 Hz-4 kHz, steeper above, steep low cut ~60 Hz. Electronic: log-log slope -0.75 vs pop -0.94 => ~-4.5 vs -5.7 dB/oct per-Hz. Pink is -3 dB/oct per-Hz => dance ~1.5-2 dB/oct darker than pink => octave/third-oct BAND power falls ~1.5-2 dB per octave. (My mixreport slope is band-power: target ~ -1.5 to -2.0 dB/oct.)
- only 0-100 Hz bands rose relative to RMS 1955-2016.
- Derived band targets vs 500-2k (from -4.5..-5 dB/oct model): 250-500: -0.1..-0.8; 2-6k: -3.7..-4.6; 6-20k: <= -5.8..-7.5 (real masters fall faster). <250: references only.
- low zones: sub 20-60, bass 60-120, mud 120-250, box 250-500. 2 dB build-up at 80 Hz eats headroom.
## Stereo
- 101 DnB releases: corr <120 Hz median 1.00 (all >=0.94); 120-400: 0.95; width starts ~400 Hz; whole-mix corr never < 0.40. Mono cutoffs 100-300 Hz; techno mono < 80 Hz ok; club subs mono < 80-120.
- S/M = (1-rho)/(1+rho): rho .95 -> S -16 dB; .7 -> -7.5; .4 -> -3.7.
## Loudness
- 10 dance chart hits: I -6.2..-11.3 (mean -8.3); max short-term mean -6.1 (-8.6..-4.5); LRA 6.6; TP -0.29..+0.92. PLR 6.4-11.2 (club ones 6.4-8.6).
- DnB 101 tracks: I median -6.3 (80%: -9..-4); drop (loudest 30 s) median -4.9; TT DR 4.8; LRA 7.4.
- genre guide: techno/tech house -6..-8 LUFS crest 6-9 dB; melodic -8..-11.
- PSR: -12 LUFS @ PSR 8 open; -7 @ PSR 4 distorted.
- premaster peaks -10..-4 dBFS, never > -3, no limiter.
- Spotify -14 (TP -1, or -2 dBTP if louder than -14); Apple -16; YouTube -14; Beatport none.
## Mix/master practice
- sidechain heavy: thr ~-25, ratio 16:1+, release to tempo (1/4 note: 105: 571 ms, 126: 476, 130: 462, 132: 455, 140: 429, 174: 345; 1/8 half).
- kick leads, bass 1-2 dB under; HP non-bass ~100 Hz.
- mix bus 2:1, med-fast attack, 4-5 dB GR (Attack). Mastering limiter 3-6 dB peak trim (SOS) or ~2 dB (max 4) (DnB pro). Multiband 1.25:1 thr -30, <=6 dB. EQ moves at 80 Hz and 15 kHz.
- soft clip before limiter, 4x oversampling. >= 1 dB TP headroom.
## Vocal chain
- HP 50-100 (90 @ 48 dB/oct); mud 200-500; presence 1.5-5k only +-1-2 dB; sparkle +1.5 @ 9k; air +3 dB shelf 12k (dark vocal) / 16k (bright).
- sibilance 4-10k mostly 5-8k; harsh peaks 3-8k.
- comp 2:1-4:1, ~10 ms attack, 50-100 ms release, up to ~5 dB GR; harsh band 2-5k 4:1 10-20 ms / 50-100 ms 4-6 dB; parallel >20 dB GR blended -20..-15 dB.
- reverb pre-delay 30-100+ ms, return LP 3-4k, HP 150; decay 1.6-1.7 s ambience, 2.7 s plate; delay dotted-8th (126: 357 ms, 174: 259 ms), 3-4 repeats.
- lead vocal ~2.7 dB above accompaniment (pop, 95% CI 2.1-3.4); 1-2 dB average all genres.
## Deliverables
- premaster 24/32-bit WAV native rate, no limiter/normalize/dither, bar of silence head/tail, name Title_Version_Premaster.
- master 24-bit native rate (no dither needed at 24-bit); ISRC per recording; Beatport WAV 16/24-bit 44.1k+, BPM+key tags.
- stems 24-bit WAV, all start at bar 1, dry + wet prints of signature FX, master bus off, groups drums/bass/music/lead vox/backing vox/FX.
## Amateur signs
- corr < 0.94 under 120 Hz, < ~0.9 at 120-400; whole mix < 0.4; short-term > -5 LUFS w/ distortion; PSR <= 4; limiter GR > 4-6 dB; TP > -2 dBTP on loud master (Spotify); integrated quieter than -11 (dance) or -9 (DnB); broad 3-6k boosts; no de-essing; vocal <= 0 dB vs instrumental; 120-500 build-up; sub < 40 Hz eating headroom.

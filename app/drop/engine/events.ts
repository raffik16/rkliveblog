import type { DrumName } from './kit'

// What the song is written in. Every event has a start (`at`) and most a length (`len`), both
// in beats from the start of its block. A block is four bars; the song is sixteen of them.

/** The eight channels of the mix, each with its own pad on the page, and the effects. */
export type Part = 'kick' | 'snare' | 'hats' | 'sub' | 'wobble' | 'growl' | 'screech' | 'keys'
export type Channel = Part | 'fx'

export const PARTS: Part[] = ['kick', 'snare', 'hats', 'sub', 'wobble', 'growl', 'screech', 'keys']

export type Vowel = 'a' | 'e' | 'i' | 'o' | 'u'

/** A one-shot from the kit */
export interface Hit {
  kind: 'hit'
  at: number
  drum: DrumName
  part: Channel
  gain?: number
  /** Playback rate: above 1 is higher and shorter */
  rate?: number
}

/** A sine, the weight under everything. Ducks under each kick with the rest of the music. */
export interface SubNote {
  kind: 'sub'
  at: number
  len: number
  midi: number
  /** Semitones the pitch slides by, over the last `slide` beats (all of it by default) */
  glide?: number
  slide?: number
  level?: number
}

/**
 * The wobble: saws through a resonant low-pass whose cutoff an LFO opens and closes in time
 * with the song, then driven hard. `rates` is a list of [beats, cycles per beat]: 2 is an
 * eighth-note wobble, 3 a triplet, 4 a sixteenth.
 */
export interface WobbleNote {
  kind: 'wobble'
  at: number
  len: number
  midi: number
  rates: [beats: number, cyclesPerBeat: number][]
  /** Hz the filter closes to and opens to */
  lo?: number
  hi?: number
  /** Resonance in dB */
  reso?: number
  drive?: number
  /** 'wub' opens and closes evenly; 'snap' opens at once and closes slowly */
  shape?: 'wub' | 'snap'
  glide?: number
  slide?: number
  level?: number
}

/**
 * The growl: a saw whose pitch is shaken by a second oscillator (FM), sung through three
 * band-pass filters tuned to the formants of a vowel, then driven. Moving from one vowel to
 * the next is what makes it talk: o to i is the "yoi".
 */
export interface GrowlNote {
  kind: 'growl'
  at: number
  len: number
  midi: number
  vowels: Vowel[]
  /** FM index at the start and end of the note: how hard the modulator shakes the pitch */
  fm?: [number, number]
  /** Modulator frequency as a multiple of the note's */
  ratio?: number
  drive?: number
  /** Chop the note into this many pieces per beat */
  stutter?: number
  glide?: number
  slide?: number
  level?: number
}

/** The screech: a high, bright, frequency-modulated saw, distorted until it screams */
export interface ScreechNote {
  kind: 'screech'
  at: number
  len: number
  midi: number
  glide?: number
  slide?: number
  /** Vibrato rate in Hz */
  vib?: number
  level?: number
}

/** The Pocket Synth itself, playing one of its presets */
export interface KeysNote {
  kind: 'keys'
  at: number
  len: number
  notes: number[]
  sound: 'Pad' | 'Pluck' | 'Lead'
  level?: number
}

/** A voice made of the same formant filters as the growl, without the violence */
export interface VoxNote {
  kind: 'vox'
  at: number
  len: number
  midi: number
  vowels: Vowel[]
  glide?: number
  level?: number
}

/** Noise through a band-pass filter that climbs from one frequency to another */
export interface Riser {
  kind: 'riser'
  at: number
  len: number
  from: number
  to: number
  gain: [number, number]
}

/** Two detuned saws climbing in pitch, from one note to another */
export interface Siren {
  kind: 'siren'
  at: number
  len: number
  from: number
  to: number
  gain: [number, number]
}

/** Noise falling away after a drop */
export interface Fall {
  kind: 'fall'
  at: number
  len: number
  gain: number
}

/** The keys' own filters: the build opens them, thins them out, closes them */
export interface Sweep {
  kind: 'sweep'
  at: number
  len: number
  filter: 'lp' | 'hp'
  from: number
  to: number
}

export type Ev =
  | Hit
  | SubNote
  | WobbleNote
  | GrowlNote
  | ScreechNote
  | KeysNote
  | VoxNote
  | Riser
  | Siren
  | Fall
  | Sweep

/** The pad on the page an event lights, if any */
export function channelOf(ev: Ev): Channel | null {
  switch (ev.kind) {
    case 'hit':
      return ev.part
    case 'sub':
    case 'wobble':
    case 'growl':
    case 'screech':
      return ev.kind
    case 'keys':
    case 'vox':
      return 'keys'
    case 'sweep':
      return null
    default:
      return 'fx'
  }
}

export const isBass = (ev: Ev): ev is WobbleNote | GrowlNote | ScreechNote =>
  ev.kind === 'wobble' || ev.kind === 'growl' || ev.kind === 'screech'

// ---------------------------------------------------------------------------------- pitch

const PITCH: Record<string, number> = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 }

/** 'F1' -> 29, 'Ab4' -> 68, 'C#5' -> 73 */
export function n(name: string) {
  const match = /^([A-G])(b|#)?(-?\d)$/.exec(name)
  if (!match) throw new Error(`Not a note: ${name}`)
  const [, letter, accidental, octave] = match
  return 12 * (Number(octave) + 1) + PITCH[letter] + (accidental === 'b' ? -1 : accidental ? 1 : 0)
}

export const midiToHz = (midi: number) => 440 * Math.pow(2, (midi - 69) / 12)

// --------------------------------------------------------------------------------- the LFO

/** How far through its wobble cycle a note is, `beats` after it started (whole cycles count) */
export function wobblePhase(note: WobbleNote, beats: number) {
  let phase = 0
  let left = Math.max(0, beats)
  let rate = note.rates[0][1]
  for (const [length, r] of note.rates) {
    rate = r
    const used = Math.min(left, length)
    phase += used * r
    left -= used
    if (left <= 0) return phase
  }
  return phase + left * rate
}

/** 0 (closed) .. 1 (open): where the wobble's filter is, `beats` after the note started */
export function wobbleOpen(note: WobbleNote, beats: number) {
  const phase = wobblePhase(note, beats)
  const p = phase - Math.floor(phase)
  if (note.shape === 'snap') return p < 0.1 ? p / 0.1 : Math.pow(1 - (p - 0.1) / 0.9, 1.7)
  return 0.5 - 0.5 * Math.cos(p * Math.PI * 2)
}

export const WOBBLE_LO = 65
export const WOBBLE_HI = 2400

/** The wobble filter's cutoff in Hz, `beats` after the note started */
export function wobbleCutoff(note: WobbleNote, beats: number) {
  const lo = note.lo ?? WOBBLE_LO
  const hi = note.hi ?? WOBBLE_HI
  return lo * Math.pow(hi / lo, wobbleOpen(note, beats))
}

/** The cycles per beat a wobble is running at, `beats` after it started */
export function wobbleRate(note: WobbleNote, beats: number) {
  let left = beats
  for (const [length, rate] of note.rates) {
    if (left < length) return rate
    left -= length
  }
  return note.rates[note.rates.length - 1][1]
}

// ------------------------------------------------------------------------------- formants

// The first three resonances of the human vocal tract for each vowel, roughly, in Hz. Three
// band-pass filters set to one row make a buzz sound like that vowel; gliding between two rows
// makes it say a diphthong.
export const FORMANTS: Record<Vowel, [number, number, number]> = {
  a: [800, 1150, 2900],
  e: [400, 1900, 2600],
  i: [280, 2250, 2950],
  o: [450, 800, 2830],
  u: [325, 700, 2530],
}

/** Where a vowel sits on the VOWEL knob, from the darkest to the brightest */
export const VOWEL_ORDER: Vowel[] = ['u', 'o', 'a', 'e', 'i']

/** When each of a note's vowels is reached, as fractions of the note: held, glided, held */
export function vowelTimes(count: number): number[] {
  if (count === 1) return [0]
  if (count === 2) return [0.2, 0.75]
  return Array.from({ length: count }, (_, i) => 0.1 + (0.8 * i) / (count - 1))
}

/** The vowel a note is on, as a position 0..4 along VOWEL_ORDER, `fraction` of the way in */
export function vowelAt(vowels: Vowel[], fraction: number) {
  const times = vowelTimes(vowels.length)
  const pos = vowels.map((v) => VOWEL_ORDER.indexOf(v))
  if (fraction <= times[0]) return pos[0]
  for (let i = 1; i < times.length; i++) {
    if (fraction <= times[i]) {
      const f = (fraction - times[i - 1]) / (times[i] - times[i - 1])
      return pos[i - 1] + (pos[i] - pos[i - 1]) * f
    }
  }
  return pos[pos.length - 1]
}

export const RATE_NAMES: Record<number, string> = {
  1: '1/4',
  2: '1/8',
  3: '1/8T',
  4: '1/16',
  6: '1/16T',
  8: '1/32',
}

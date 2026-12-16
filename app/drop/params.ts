// The controls on the /drop body: the MIX knobs you turn, and the BASS dials that turn
// themselves to show what the bass voice is doing.

import { RATE_NAMES, VOWEL_ORDER, type Part } from './engine/events'
import type { Readout } from './engine/engine'
import { crushBits, djHighpass, djLowpass, GATE_NAMES, type Mix } from './engine/session'

const NOTE_NAMES = ['C', 'C♯', 'D', 'D♯', 'E', 'F', 'F♯', 'G', 'G♯', 'A', 'A♯', 'B']
export const noteName = (midi: number) => `${NOTE_NAMES[midi % 12]}${Math.floor(midi / 12) - 1}`

const pct = (v: number) => `${Math.round(v * 100)}%`
const hz = (v: number) => (v >= 1000 ? `${(v / 1000).toFixed(1)} kHz` : `${Math.round(v)} Hz`)
const clamp01 = (n: number) => Math.min(1, Math.max(0, n))

export type MixKey = keyof Mix

export interface MixDef {
  key: MixKey
  label: string
  /** Read out in full, by the screen and to assistive technology */
  name: string
  min: number
  max: number
  /** Values snap to multiples of this */
  step?: number
  /** Drawn from the middle: below it does one thing, above it another */
  bipolar?: boolean
  format: (value: number) => string
}

export const MIX_KNOBS: MixDef[] = [
  {
    key: 'filter',
    label: 'Filter',
    name: 'DJ filter',
    min: 0,
    max: 1,
    bipolar: true,
    format: (v) => {
      const lp = djLowpass(v)
      const hp = djHighpass(v)
      if (lp < 20000) return `LP ${hz(lp)}`
      if (hp > 20) return `HP ${hz(hp)}`
      return 'Open'
    },
  },
  { key: 'reso', label: 'Reso', name: 'Filter resonance', min: 0, max: 1, format: pct },
  { key: 'echo', label: 'Echo', name: 'Echo', min: 0, max: 1, format: pct },
  { key: 'reverb', label: 'Reverb', name: 'Reverb', min: 0, max: 1, format: pct },
  {
    key: 'crush',
    label: 'Crush',
    name: 'Bit crusher',
    min: 0,
    max: 1,
    format: (v) => (crushBits(v) ? `${crushBits(v)} bit` : 'Off'),
  },
  {
    key: 'gate',
    label: 'Gate',
    name: 'Gate',
    min: 0,
    max: 4,
    step: 1,
    format: (v) => GATE_NAMES[Math.round(v)],
  },
  {
    key: 'tempo',
    label: 'Tempo',
    name: 'Tempo',
    min: 100,
    max: 170,
    step: 1,
    format: (v) => `${Math.round(v)} BPM`,
  },
  { key: 'volume', label: 'Volume', name: 'Volume', min: 0, max: 1, format: pct },
]

/** Knob position (0..1) to value, and back */
export function fromPosition(def: MixDef, position: number) {
  const value = def.min + (def.max - def.min) * clamp01(position)
  return def.step ? Math.round(value / def.step) * def.step : value
}

export function toPosition(def: MixDef, value: number) {
  return clamp01((value - def.min) / (def.max - def.min))
}

// ----------------------------------------------------------------------------- the dials

export interface GaugeDef {
  key: string
  label: string
  /** Where the dial points for a reading, 0..1 */
  position: (r: Readout) => number
  format: (r: Readout) => string
}

const CUTOFF_LO = 50
const CUTOFF_HI = 4000
const NOTE_LO = 24
const NOTE_HI = 72

export const GAUGES: GaugeDef[] = [
  {
    key: 'cutoff',
    label: 'Cutoff',
    position: (r) =>
      r.cutoff ? clamp01(Math.log(r.cutoff / CUTOFF_LO) / Math.log(CUTOFF_HI / CUTOFF_LO)) : 0,
    format: (r) => hz(r.cutoff),
  },
  { key: 'reso', label: 'Reso', position: (r) => clamp01(r.reso), format: (r) => pct(r.reso) },
  {
    key: 'rate',
    label: 'Rate',
    // A quarter turn for each doubling: 1/4, 1/8, 1/16, 1/32
    position: (r) => (r.rate ? clamp01((Math.log2(r.rate) + 1) / 4) : 0),
    format: (r) => RATE_NAMES[r.rate] ?? '—',
  },
  {
    key: 'drive',
    label: 'Drive',
    position: (r) => clamp01(r.drive / 10),
    format: (r) => `${r.drive.toFixed(0)}×`,
  },
  {
    key: 'fm',
    label: 'FM',
    position: (r) => clamp01(r.fm / 8),
    format: (r) => r.fm.toFixed(1),
  },
  {
    key: 'vowel',
    label: 'Vowel',
    position: (r) => clamp01(r.vowel / (VOWEL_ORDER.length - 1)),
    format: (r) => VOWEL_ORDER[Math.round(r.vowel)].toUpperCase(),
  },
  {
    key: 'note',
    label: 'Note',
    position: (r) => clamp01((r.note - NOTE_LO) / (NOTE_HI - NOTE_LO)),
    format: (r) => noteName(Math.round(r.note)),
  },
  {
    key: 'duck',
    label: 'Duck',
    // Turned up as the kick pushes the music down
    position: (r) => clamp01((1 - r.duck) / 0.7),
    format: (r) => `−${Math.round((1 - r.duck) * 100)}%`,
  },
]

// ------------------------------------------------------------------------------ the pads

export const PART_LABELS: Record<Part, string> = {
  kick: 'Kick',
  snare: 'Snare',
  hats: 'Hats',
  sub: 'Sub',
  wobble: 'Wobble',
  growl: 'Growl',
  screech: 'Screech',
  keys: 'Keys',
}

/** The LISTEN buttons: which parts each one leaves playing */
export const LISTEN: { id: string; label: string; parts: Part[] }[] = [
  {
    id: 'all',
    label: 'All',
    parts: ['kick', 'snare', 'hats', 'sub', 'wobble', 'growl', 'screech', 'keys'],
  },
  { id: 'drums', label: 'Drums', parts: ['kick', 'snare', 'hats'] },
  { id: 'bass', label: 'Bass', parts: ['sub', 'wobble', 'growl', 'screech'] },
  { id: 'keys', label: 'Keys', parts: ['keys'] },
]

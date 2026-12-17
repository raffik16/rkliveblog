// "Bite Size": the song, written out. 140 BPM in F minor, sixteen blocks of four bars, the
// same shape as the Pocket Synth's sixteen-step pattern with a block where each step was.
//
//   1-2   intro      the synth's Pad and Pluck presets, a filter opening over eight bars
//   3-4   build      four on the floor, a snare roll speeding up, risers, then two beats of nothing
//   5-8   drop       half-time drums; wobble, growl and screech answering each other
//   9-10  break      the hook sung by the formant voice, then played again
//   11-12 build
//   13-16 drop 2     heavier, a double-time switch-up, and an ending that falls through the floor
//
// Every event's `at` and `len` are in beats from the start of its block.

import {
  n,
  type Ev,
  type GrowlNote,
  type Hit,
  type KeysNote,
  type ScreechNote,
  type SubNote,
  type Vowel,
  type VoxNote,
  type WobbleNote,
} from './events'

export const BEATS_PER_BLOCK = 16
export const STEPS_PER_BLOCK = 64

// Wobble rates, in cycles per beat
const E = 2 // eighth notes
const T = 3 // eighth-note triplets
const S = 4 // sixteenths
const ST = 6 // sixteenth-note triplets
const TT = 8 // thirty-seconds

// ------------------------------------------------------------------------------ notation

type Opts<T> = Partial<Omit<T, 'kind' | 'at' | 'len' | 'midi'>>

const sub = (at: number, len: number, note: string, o: Opts<SubNote> = {}): SubNote => ({
  kind: 'sub',
  at,
  len,
  midi: n(note),
  ...o,
})

const wob = (
  at: number,
  len: number,
  note: string,
  rates: WobbleNote['rates'],
  o: Opts<WobbleNote> = {}
): WobbleNote => ({ kind: 'wobble', at, len, midi: n(note), rates, ...o })

const growl = (
  at: number,
  len: number,
  note: string,
  vowels: Vowel[],
  o: Opts<GrowlNote> = {}
): GrowlNote => ({ kind: 'growl', at, len, midi: n(note), vowels, ...o })

const scr = (at: number, len: number, note: string, o: Opts<ScreechNote> = {}): ScreechNote => ({
  kind: 'screech',
  at,
  len,
  midi: n(note),
  ...o,
})

const vox = (
  at: number,
  len: number,
  note: string,
  vowels: Vowel[],
  o: Opts<VoxNote> = {}
): VoxNote => ({ kind: 'vox', at, len, midi: n(note), vowels, ...o })

const hit = (at: number, drum: Hit['drum'], part: Hit['part'], gain = 1, rate = 1): Hit => ({
  kind: 'hit',
  at,
  drum,
  part,
  gain,
  rate,
})

const laser = (at: number, rate = 1, gain = 0.55) => hit(at, 'laser', 'screech', gain, rate)

/** Move events later by `beats` */
const shift = (events: Ev[], beats: number): Ev[] => events.map((e) => ({ ...e, at: e.at + beats }))

// A drum part written as text, one character a sixteenth, spaces ignored. Kick and snare:
// x hit, o softer. Hats: x accented, h closed, o open, c crash.
function drums(part: 'kick' | 'snare' | 'hats', pattern: string, from = 0, gain = 1): Hit[] {
  const out: Hit[] = []
  ;[...pattern.replace(/\s/g, '')].forEach((ch, i) => {
    const at = from + i / 4
    if (part === 'kick' && ch !== '.')
      out.push(hit(at, 'kick', 'kick', ch === 'x' ? gain : gain * 0.7))
    if (part === 'snare' && ch !== '.')
      out.push(hit(at, 'snare', 'snare', ch === 'x' ? gain : gain * 0.55))
    if (part === 'hats') {
      if (ch === 'x') out.push(hit(at, 'hat', 'hats', gain))
      if (ch === 'h') out.push(hit(at, 'hat', 'hats', gain * 0.5))
      if (ch === 'o') out.push(hit(at, 'open', 'hats', gain * 0.7))
      if (ch === 'c') out.push(hit(at, 'crash', 'hats', gain * 0.75))
    }
  })
  return out
}

/** A snare roll from one beat to another, `perBeat` hits a beat, getting louder and higher */
function roll(
  from: number,
  to: number,
  perBeat: number,
  gain: [number, number],
  rate: [number, number]
) {
  const out: Hit[] = []
  const count = Math.round((to - from) * perBeat)
  for (let i = 0; i < count; i++) {
    const f = count > 1 ? i / (count - 1) : 0
    out.push(
      hit(
        from + i / perBeat,
        'roll',
        'snare',
        gain[0] + (gain[1] - gain[0]) * f,
        rate[0] + (rate[1] - rate[0]) * f
      )
    )
  }
  return out
}

// ------------------------------------------------------------------------- chords, hook

const CHORD: Record<string, string[]> = {
  Fm: ['F3', 'Ab3', 'C4', 'F4'],
  Db: ['F3', 'Ab3', 'Db4', 'F4'],
  Ab: ['Eb3', 'Ab3', 'C4', 'Eb4'],
  Eb: ['Eb3', 'G3', 'Bb3', 'Eb4'],
  Bbm: ['F3', 'Bb3', 'Db4', 'F4'],
  C: ['E3', 'G3', 'C4', 'E4'],
}
const ROOT: Record<string, string> = {
  Fm: 'F1',
  Db: 'Db2',
  Ab: 'Ab1',
  Eb: 'Eb2',
  Bbm: 'Bb1',
  C: 'C2',
}
const VERSE = ['Fm', 'Db', 'Ab', 'Eb']
const RISE = ['Fm', 'Db', 'Bbm', 'C']

const pads = (chords: string[], level = 0.1, cut = 16): KeysNote[] =>
  chords.map((name, bar) => ({
    kind: 'keys',
    at: bar * 4,
    len: Math.min(3.9, cut - bar * 4),
    notes: CHORD[name].map(n),
    sound: 'Pad',
    level,
  }))

const subs = (chords: string[], level = 0.5, len = 3.75): SubNote[] =>
  chords.map((name, bar) => sub(bar * 4, len, ROOT[name], { level }))

// The hook, a 3-3-2 rhythm over each chord: four bars of [sixteenth, note]
const HOOK: [number, string][][] = [
  [
    [0, 'F5'],
    [3, 'C5'],
    [6, 'Ab4'],
    [8, 'F5'],
    [10, 'G5'],
    [12, 'Ab5'],
    [14, 'G5'],
  ],
  [
    [0, 'F5'],
    [3, 'Db5'],
    [6, 'Ab4'],
    [8, 'F5'],
    [10, 'Eb5'],
    [12, 'Db5'],
    [14, 'C5'],
  ],
  [
    [0, 'Eb5'],
    [3, 'C5'],
    [6, 'Ab4'],
    [8, 'Eb5'],
    [10, 'F5'],
    [12, 'G5'],
    [14, 'Ab5'],
  ],
  [
    [0, 'G5'],
    [3, 'Eb5'],
    [6, 'Bb4'],
    [8, 'G5'],
    [10, 'F5'],
    [12, 'Eb5'],
    [14, 'C5'],
  ],
]

const pluck = (notes: [number, string][], from: number, level = 0.28, len = 0.45): KeysNote[] =>
  notes.map(([step, note]) => ({
    kind: 'keys',
    at: from + step / 4,
    len,
    notes: [n(note)],
    sound: 'Pluck',
    level,
  }))

const hook = (level = 0.28) => HOOK.flatMap((bar, i) => pluck(bar, i * 4, level))

// The hook again, slowed down and sung: [at, length, note, vowels]
const SUNG: [number, number, string, Vowel[]][] = [
  [0, 1.5, 'C5', ['a']],
  [1.5, 1, 'Ab4', ['o']],
  [2.5, 1.5, 'F4', ['a', 'o']],
  [4, 1.5, 'Db5', ['a']],
  [5.5, 1, 'C5', ['o']],
  [6.5, 1.5, 'Ab4', ['a', 'u']],
  [8, 1.5, 'Eb5', ['a']],
  [9.5, 1, 'C5', ['o']],
  [10.5, 1.5, 'Ab4', ['a']],
  [12, 1, 'G4', ['o']],
  [13, 1, 'Bb4', ['a']],
  [14, 2, 'C5', ['a', 'o', 'u']],
]
const sung = (level = 0.3) =>
  SUNG.map(([at, len, note, vowels]) => vox(at, len, note, vowels, { level }))

// Eighth-note arpeggios up and back down each chord, for the builds
const ARP: Record<string, string[]> = {
  Fm: ['F4', 'Ab4', 'C5', 'F5', 'Ab5', 'F5', 'C5', 'Ab4'],
  Db: ['F4', 'Ab4', 'Db5', 'F5', 'Ab5', 'F5', 'Db5', 'Ab4'],
  Bbm: ['F4', 'Bb4', 'Db5', 'F5', 'Bb5', 'F5', 'Db5', 'Bb4'],
  C: ['E4', 'G4', 'C5', 'E5', 'G5', 'E5', 'C5', 'G4'],
}
const arps = (chords: string[], perBeat: number, level: number, until = 16): KeysNote[] =>
  chords.flatMap((name, bar) =>
    Array.from({ length: 4 * perBeat }, (_, i): [number, string] => [
      (i * 4) / perBeat,
      ARP[name][i % 8],
    ])
      .filter(([step]) => bar * 4 + step / 4 < until)
      .flatMap(([step, note]) => pluck([[step, note]], bar * 4, level, 0.8 / perBeat))
  )

// ------------------------------------------------------------------------------- intro

const introA: Ev[] = [
  { kind: 'sweep', at: 0, len: 0.25, filter: 'hp', from: 20, to: 20 },
  { kind: 'sweep', at: 0, len: 16, filter: 'lp', from: 420, to: 1700 },
  ...pads(VERSE, 0.11),
  ...hook(0.3),
  vox(0, 3.5, 'C5', ['u', 'o'], { level: 0.12 }),
  vox(8, 3.5, 'Eb5', ['u', 'o'], { level: 0.12 }),
  hit(14, 'reverse', 'fx', 0.5),
]

const introB: Ev[] = [
  { kind: 'sweep', at: 0, len: 16, filter: 'lp', from: 1700, to: 9000 },
  ...pads(VERSE, 0.1),
  ...hook(0.28),
  ...subs(VERSE, 0.3),
  hit(0, 'crash', 'hats', 0.45),
  ...drums('kick', 'x.........x..... x.........x..... x.........x..... x.........x.x...', 0, 0.8),
  ...drums('snare', '........o....... ........o....... ........o....... ........o...o.oo', 0, 0.8),
  ...drums('hats', 'h.h.x.h.h.h.x.h. h.h.x.h.h.h.x.h. h.h.x.h.h.h.x.h. h.h.x.h.h.h.x.o.', 0, 0.8),
  hit(14, 'reverse', 'fx', 0.55),
]

// ------------------------------------------------------------------------------- builds

function buildA(second: boolean): Ev[] {
  return [
    { kind: 'sweep', at: 0, len: 0.25, filter: 'lp', from: 8000, to: 8000 },
    { kind: 'sweep', at: 0, len: 16, filter: 'hp', from: 20, to: 260 },
    ...pads(RISE, 0.08),
    ...arps(RISE, 2, 0.19),
    ...subs(RISE, 0.4, 4),
    hit(0, 'crash', 'hats', 0.5),
    ...drums('kick', 'x...x...x...x...'.repeat(4), 0, 0.75),
    ...roll(0, 8, 1, [0.4, 0.5], [1, 1]),
    ...roll(8, 16, 2, [0.5, 0.65], [1, 1.08]),
    ...drums('hats', '..h...h...h...h.'.repeat(4), 0, 0.7),
    { kind: 'riser', at: 0, len: 16, from: 300, to: 2400, gain: [0.02, second ? 0.16 : 0.13] },
    { kind: 'siren', at: 0, len: 16, from: n('F3'), to: n('F4'), gain: [0, 0.05] },
    // The second time round the voice joins in, a little higher every bar
    ...(second
      ? [
          vox(3, 0.75, 'Ab4', ['a', 'o'], { level: 0.2 }),
          vox(7, 0.75, 'Bb4', ['a', 'o'], { level: 0.22 }),
          vox(11, 0.75, 'Db5', ['a', 'o'], { level: 0.24 }),
          vox(15, 0.75, 'E5', ['a', 'o'], { level: 0.26 }),
        ]
      : []),
  ]
}

// The second half of a build ends two beats early. What is left is the reverse crash and a
// voice going "yoi", and then the drop.
function buildB(second: boolean): Ev[] {
  return [
    { kind: 'sweep', at: 0, len: 0.25, filter: 'lp', from: 8000, to: 8000 },
    { kind: 'sweep', at: 0, len: 14, filter: 'hp', from: 260, to: 1500 },
    ...pads(RISE, 0.09, 14),
    ...arps(RISE, 4, 0.18, 14),
    sub(0, 14, 'F1', { glide: 12, level: 0.4 }),
    ...drums('kick', 'x.x.x.x.x.x.x.x. x.x.x.x.x.x.x.x.', 0, 0.65),
    ...drums('kick', 'xxxxxxxxxxxxxxxx xxxxxxxx', 8, 0.42),
    ...roll(0, 8, 4, [0.5, 0.65], [1.05, 1.2]),
    ...roll(8, 14, 8, [0.6, 0.8], [1.2, 1.7]),
    ...drums('hats', 'h.h.h.h.h.h.h.h.'.repeat(2) + 'hhhhhhhhhhhhhhhh hhhhhhhh', 0, 0.75),
    { kind: 'riser', at: 0, len: 14, from: 2400, to: 10000, gain: [0.13, second ? 0.36 : 0.32] },
    { kind: 'siren', at: 0, len: 14, from: n('F4'), to: n('F5'), gain: [0.05, 0.12] },
    hit(14, 'reverse', 'fx', 0.8),
    vox(14, 1.8, 'C5', ['u', 'o', 'i'], { glide: 5, level: 0.34 }),
    ...(second ? [growl(15.25, 0.5, 'F1', ['o', 'i'], { fm: [0.5, 3], level: 0.35 })] : []),
  ]
}

// --------------------------------------------------------------------------------- drops

// The drop's drums, four bars: half time, the kick on one, the snare on three
function dropDrums(fill: 'roll' | 'stop' | 'none', crash = true): Ev[] {
  return [
    ...(crash ? [hit(0, 'crash', 'hats', 0.8)] : []),
    ...drums(
      'kick',
      'x.........x..... x......x..x..... x.........x..... ' +
        (fill === 'stop' ? 'x...............' : 'x.........x...x.')
    ),
    ...drums('snare', '........x.......'.repeat(4)),
    ...(fill === 'roll' ? roll(15.25, 16, 4, [0.5, 0.8], [1, 1.15]) : []),
    ...drums(
      'hats',
      'h.x.h.x.h.x.h.x. h.x.h.x.h.xhh.xo h.x.h.x.h.x.h.x. ' +
        (fill === 'stop' ? 'h.x.h.x.........' : 'h.x.h.x.hhxhxhxh'),
      0,
      0.75
    ),
  ]
}

// Bars one and two: the call (the wobble), the "yoi" on the snare, and an answer
function dropA(v: number): Ev[] {
  const answer: Ev[][] = [
    [scr(3, 0.5, 'C5', { glide: 5 }), scr(3.5, 0.5, 'Eb5', { glide: -2 })],
    [scr(3, 0.25, 'F5'), scr(3.25, 0.25, 'Eb5'), scr(3.5, 0.5, 'C5', { glide: -5, vib: 7 })],
    [scr(3, 1, 'Ab5', { glide: -3, vib: 7, slide: 0.5 })],
    [laser(3), laser(3.25, 1.2), scr(3.5, 0.5, 'C6', { glide: -12 })],
  ]
  const yoi: Vowel[][] = [
    ['o', 'i'],
    ['o', 'i'],
    ['u', 'a'],
    ['o', 'i', 'o'],
  ]
  const second = v >= 2 ? 'Bb1' : 'Db2'
  return [
    sub(0, 1.75, 'F1'),
    wob(0, 1.5, 'F1', [
      [1, E],
      [0.5, S],
    ]),
    growl(1.75, 0.25, v % 2 ? 'Bb1' : 'Ab1', ['a'], { fm: [4, 1] }),
    growl(2, 0.875, 'F1', yoi[v], { fm: [0.5, 3] }),
    sub(2, 0.875, 'F1'),
    ...answer[v],
    sub(4, 1.75, second),
    wob(
      4,
      2,
      second,
      v % 2
        ? [
            [1, T],
            [1, S],
          ]
        : [[2, T]],
      { reso: 14, hi: 2000 }
    ),
    growl(6, 1, 'C2', ['u', 'a', 'o'], { fm: [1, 4], stutter: 4 }),
    sub(6, 1, 'C2'),
    laser(7),
    laser(7.5, 1.2),
    growl(7.25, 0.25, 'Eb2', ['i'], { fm: [3, 3] }),
    growl(7.5, 0.5, 'F2', ['a', 'u'], { glide: -12 }),
  ]
}

// Bars three and four: the call again, a longer answer, and a fill that dives into the next phrase
function dropB(v: number, last: boolean): Ev[] {
  const answer: Ev[][] = [
    [scr(11, 1, 'Ab5', { glide: -3, vib: 7, slide: 0.5 })],
    [scr(11, 0.5, 'C6'), scr(11.5, 0.5, 'Bb5', { glide: -2 })],
    [scr(11, 0.25, 'Ab5'), scr(11.25, 0.25, 'G5'), scr(11.5, 0.5, 'F5', { glide: 7, vib: 8 })],
    [laser(11), laser(11.25, 1.1), laser(11.5, 1.2), laser(11.75, 1.3)],
  ]
  const bars3: Ev[] = [
    sub(8, 1.75, 'F1'),
    wob(8, 1.5, 'F1', [
      [0.5, S],
      [1, E],
    ]),
    growl(9.75, 0.25, 'Bb1', ['a'], { fm: [4, 1] }),
    growl(10, 0.875, 'F1', v % 2 ? ['i', 'a'] : ['o', 'i'], { fm: [0.5, 3] }),
    sub(10, 0.875, 'F1'),
    ...answer[v],
  ]
  if (last) {
    // The end of the first drop: everything slides two octaves down over three beats
    return [
      ...bars3,
      wob(
        12,
        3.5,
        'F1',
        [
          [2, E],
          [1.5, S],
        ],
        { glide: -24, slide: 3 }
      ),
      growl(12, 3.5, 'F2', ['o', 'i', 'a', 'u'], { fm: [2, 6], glide: -24, slide: 3, level: 0.4 }),
      sub(12, 3.5, 'F1', { glide: -24, slide: 3 }),
    ]
  }
  return [
    ...bars3,
    sub(12, 2, 'Eb2'),
    wob(12, 1, 'Eb2', [[1, S]]),
    wob(13, 1, 'Eb2', [[1, TT]], { glide: -12 }),
    growl(14, 1.25, 'F1', ['i', 'o', 'u'], { fm: [5, 0.5], glide: -7, slide: 1 }),
    sub(14, 1.25, 'F1', { glide: -7, slide: 1 }),
  ]
}

function drop(v: number, last: boolean): Ev[] {
  return [
    ...dropDrums(last ? 'stop' : 'roll'),
    ...dropA(v),
    ...dropB(v, last),
    ...(last ? [{ kind: 'fall' as const, at: 14, len: 2, gain: 0.25 }] : []),
  ]
}

// The second drop: the same skeleton, more of everything. Triplet growls, sixteenth-triplet
// wobbles, three screeches where there was one.
function dropC(v: number): Ev[] {
  const high = v % 2 ? 'Db6' : 'C6'
  return [
    ...dropDrums('roll'),
    // bar 1
    sub(0, 1.5, 'F1'),
    growl(0, 0.75, 'F1', ['a', 'o'], { fm: [6, 2], stutter: T, drive: 9 }),
    wob(0.75, 0.75, 'F1', [[0.75, ST]], { reso: 14, hi: 2800 }),
    growl(1.5, 0.25, 'Ab1', ['i'], { fm: [3, 3] }),
    growl(1.75, 0.25, 'Ab1', ['i'], { fm: [3, 3] }),
    sub(1.5, 0.5, 'Ab1'),
    growl(2, 1, 'F1', ['o', 'i', 'o'], { fm: [1, 5] }),
    sub(2, 1, 'F1'),
    scr(3, 0.25, 'F5'),
    scr(3.25, 0.25, 'Ab5'),
    scr(3.5, 0.5, high, { glide: -12 }),
    // bar 2
    sub(4, 2, 'Bb1'),
    wob(
      4,
      2,
      'Bb1',
      [
        [1, T],
        [1, ST],
      ],
      { reso: 15, hi: 3000 }
    ),
    growl(6, 0.5, 'Db2', ['a'], { stutter: TT, fm: [2, 2] }),
    growl(6.5, 0.5, 'C2', ['u', 'i'], { fm: [1, 4] }),
    sub(6, 1, 'C2'),
    laser(7),
    laser(7.25, 1.1),
    laser(7.5, 1.2),
    laser(7.75, 1.3),
    // bar 3
    sub(8, 1.5, 'F1'),
    growl(8, 0.75, 'F1', ['a', 'o'], { fm: [6, 2], stutter: T, drive: 9 }),
    wob(8.75, 0.75, 'F1', [[0.75, ST]], { reso: 14, hi: 2800 }),
    growl(9.5, 0.5, 'Ab1', ['o', 'i'], { fm: [2, 4] }),
    sub(9.5, 0.5, 'Ab1'),
    growl(10, 1, 'F1', ['i', 'a'], { fm: [1, 5] }),
    sub(10, 1, 'F1'),
    scr(11, 1, v % 2 ? 'Db6' : 'Ab5', { glide: -5, vib: 8, slide: 0.5 }),
    // bar 4
    wob(12, 0.5, 'F1', [[0.5, TT]]),
    growl(12.5, 0.5, 'Ab1', ['o', 'i']),
    wob(13, 1, 'C2', [[1, T]]),
    sub(12, 2, 'F1'),
    growl(14, 1.5, 'F1', ['i', 'a', 'o', 'u'], { fm: [8, 0.5], glide: -12, slide: 1 }),
    sub(14, 1.25, 'F1', { glide: -12, slide: 1 }),
  ]
}

// The switch-up: the drums go double time, the bass turns into a stream of eighth-note growls
function switchUp(): Ev[] {
  const line: [string, Vowel[]][] = [
    ['F1', ['o', 'i']],
    ['F1', ['a']],
    ['Ab1', ['o', 'i']],
    ['F1', ['u']],
    ['C2', ['i', 'a']],
    ['Bb1', ['o']],
    ['Ab1', ['a', 'o']],
    ['F1', ['i']],
  ]
  const events: Ev[] = [
    hit(0, 'crash', 'hats', 0.8),
    ...drums('kick', 'x.....x...x..... x.....x...x..x.. x.....x...x..... x.....x...x.....'),
    ...drums('snare', '....x.......x...'.repeat(3) + '....x.......x.xx'),
    ...drums('hats', 'hhxhhhxhhhxhhhxh'.repeat(4), 0, 0.7),
  ]
  for (let bar = 0; bar < 4; bar++) {
    line.forEach(([note, vowels], i) => {
      const at = bar * 4 + i * 0.5
      const fm: [number, number] = bar % 2 ? [3, 1] : [1, 3]
      events.push(growl(at, 0.42, note, vowels, { fm, drive: 8, level: 0.45 }))
      events.push(sub(at, 0.42, note, { level: 0.7 }))
    })
    events.push(scr(bar * 4 + 3.5, 0.5, bar % 2 ? 'Ab5' : 'C6', { glide: -7 }))
  }
  return events
}

// The end: two bars of the second drop, then hits with holes between them, then one last
// "yoi" that falls two octaves and lets the room ring
function ending(): Ev[] {
  const first = dropC(0).filter((e) => e.at < 8)
  return [
    ...first,
    // bar 3: stop-start
    hit(8, 'kick', 'kick'),
    hit(8, 'impact', 'fx', 0.6),
    hit(8, 'crash', 'hats', 0.8),
    growl(8, 0.5, 'F1', ['a'], { fm: [6, 6], drive: 9 }),
    wob(8, 0.5, 'F1', [[0.5, S]]),
    sub(8, 0.5, 'F1'),
    hit(9.5, 'kick', 'kick'),
    growl(9.5, 0.5, 'Ab1', ['o', 'i']),
    sub(9.5, 0.5, 'Ab1'),
    hit(10, 'snare', 'snare'),
    growl(10, 0.75, 'F1', ['o', 'i'], { fm: [0.5, 4] }),
    sub(10, 0.75, 'F1'),
    scr(11, 1, 'C6', { glide: -12, vib: 8, slide: 0.5 }),
    // bar 4
    hit(12, 'kick', 'kick'),
    hit(12, 'snare', 'snare'),
    hit(12, 'impact', 'fx', 0.9),
    hit(12, 'crash', 'hats', 0.9),
    growl(12, 3.5, 'F1', ['o', 'i', 'a', 'u'], { fm: [1, 7], glide: -24, slide: 3, level: 0.45 }),
    wob(
      12,
      3.5,
      'F1',
      [
        [2, E],
        [1.5, TT],
      ],
      { glide: -24, slide: 3 }
    ),
    sub(12, 3.5, 'F1', { glide: -24, slide: 3 }),
    scr(12, 2, 'F5', { glide: -24, vib: 6, level: 0.22 }),
  ]
}

// --------------------------------------------------------------------------------- break

const breakA: Ev[] = [
  { kind: 'sweep', at: 0, len: 0.25, filter: 'hp', from: 20, to: 20 },
  { kind: 'sweep', at: 0, len: 16, filter: 'lp', from: 900, to: 3400 },
  { kind: 'fall', at: 0, len: 8, gain: 0.22 },
  hit(0, 'crash', 'hats', 0.5),
  ...pads(VERSE, 0.11),
  ...sung(0.3),
  ...subs(VERSE, 0.28),
]

const breakB: Ev[] = [
  { kind: 'sweep', at: 0, len: 0.25, filter: 'hp', from: 20, to: 20 },
  { kind: 'sweep', at: 0, len: 16, filter: 'lp', from: 3400, to: 9000 },
  ...pads(VERSE, 0.1),
  ...hook(0.27),
  ...subs(VERSE, 0.3),
  ...drums('kick', 'x.........x..... '.repeat(3) + 'x.........x.....', 0, 0.7),
  ...drums('snare', '........o.......'.repeat(4), 0, 0.85),
  ...drums('hats', 'h.h.h.h.h.h.h.h.'.repeat(4), 0, 0.6),
  growl(15, 0.75, 'F1', ['o', 'i'], { fm: [0.5, 3], level: 0.4 }),
]

// ---------------------------------------------------------------------------------- song

export interface Block {
  /** The section it is part of */
  name: string
  /** How much is going on, 0..1, for the screen's map of the song */
  energy: number
  events: Ev[]
}

const DROP_START = [hit(0, 'impact', 'fx', 0.85)]

export const SONG: Block[] = [
  { name: 'Intro', energy: 0.22, events: introA },
  { name: 'Intro', energy: 0.4, events: introB },
  { name: 'Build', energy: 0.55, events: buildA(false) },
  { name: 'Build', energy: 0.75, events: buildB(false) },
  { name: 'Drop', energy: 1, events: [...DROP_START, ...drop(0, false)] },
  { name: 'Drop', energy: 0.95, events: drop(1, false) },
  { name: 'Drop', energy: 0.95, events: drop(2, false) },
  { name: 'Drop', energy: 0.95, events: drop(3, true) },
  { name: 'Break', energy: 0.3, events: breakA },
  { name: 'Break', energy: 0.45, events: breakB },
  { name: 'Build', energy: 0.6, events: buildA(true) },
  { name: 'Build', energy: 0.8, events: buildB(true) },
  { name: 'Drop 2', energy: 1, events: [...DROP_START, ...dropC(0)] },
  { name: 'Drop 2', energy: 1, events: dropC(1) },
  { name: 'Drop 2', energy: 1, events: switchUp() },
  { name: 'End', energy: 0.9, events: ending() },
]

export const TOTAL_STEPS = SONG.length * STEPS_PER_BLOCK

/** Each block's events, sorted into the sixteenth-note step they start in */
export const STEP_EVENTS: Ev[][][] = SONG.map((block) => {
  const steps: Ev[][] = Array.from({ length: STEPS_PER_BLOCK }, () => [])
  for (const ev of block.events) {
    const step = Math.min(STEPS_PER_BLOCK - 1, Math.floor(ev.at * 4 + 1e-6))
    steps[step].push(ev)
  }
  return steps
})

/** Where each section starts, for the buttons that jump to one */
export const SECTIONS = SONG.reduce<{ name: string; block: number }[]>((list, block, i) => {
  if (i === 0 || SONG[i - 1].name !== block.name) list.push({ name: block.name, block: i })
  return list
}, [])

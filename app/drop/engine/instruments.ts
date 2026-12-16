// The song's voices. Each takes a session (the mixer one playback runs through), an event and
// the time on the audio clock it starts at, builds its nodes, schedules everything it will do
// up front and goes. Nothing here runs on a JavaScript timer.

import { cutoffHz } from '../../synth/engine'
import { PRESETS } from '../../synth/params'
import { shaper } from './kit'
import {
  FORMANTS,
  midiToHz,
  vowelTimes,
  wobbleCutoff,
  type Channel,
  type Fall,
  type GrowlNote,
  type Hit,
  type KeysNote,
  type Riser,
  type ScreechNote,
  type Siren,
  type SubNote,
  type Sweep,
  type VoxNote,
  type WobbleNote,
} from './events'
import type { Session } from './session'

// How far the music ducks under each kick, and how fast it comes back: the pump
export const DUCK_FLOOR = 0.3
const DUCK_HOLD = 0.05
const DUCK_RETURN = 0.075

// Every source a voice starts is stopped this long after its note ends, when its release has
// died away
const TAIL = 0.12

const gainNode = (s: Session, value: number) => {
  const g = s.ctx.createGain()
  g.gain.value = value
  return g
}

function filter(s: Session, type: BiquadFilterType, frequency: number, q = 0.7) {
  const node = s.ctx.createBiquadFilter()
  node.type = type
  node.frequency.value = frequency
  node.Q.value = q
  return node
}

function osc(s: Session, type: OscillatorType, frequency: number, detune = 0) {
  const node = s.ctx.createOscillator()
  node.type = type
  node.frequency.value = frequency
  node.detune.value = detune
  return node
}

/** Send a voice's output to its channel, and some of it to the reverb and the echo */
function route(s: Session, out: AudioNode, channel: Channel, reverb = 0, echo = 0) {
  const ch = s.channels[channel]
  out.connect(ch.dry)
  if (reverb > 0) out.connect(gainNode(s, reverb)).connect(ch.reverb)
  if (echo > 0) out.connect(gainNode(s, echo)).connect(ch.echo)
}

/** Start the sources, stop them after the note, and unhook the voice once they have */
function run(
  s: Session,
  sources: AudioScheduledSourceNode[],
  start: number,
  end: number,
  out: AudioNode
) {
  let left = sources.length
  for (const source of sources) {
    source.start(start)
    source.stop(end + TAIL)
    s.track(source)
    source.addEventListener('ended', () => {
      if (--left > 0) return
      try {
        out.disconnect()
      } catch {
        // Already gone with its session
      }
    })
  }
}

/** Attack to `peak`, hold until `end`, then fall away */
function gate(
  param: AudioParam,
  t: number,
  peak: number,
  attack: number,
  end: number,
  release: number
) {
  param.setValueAtTime(0, t)
  param.linearRampToValueAtTime(peak, t + attack)
  const hold = Math.max(end, t + attack)
  param.setValueAtTime(peak, hold)
  param.setTargetAtTime(0, hold, release)
}

/** Slide a frequency by `semitones` over the last `slide` beats of a note */
function glide(
  s: Session,
  param: AudioParam,
  base: number,
  t: number,
  len: number,
  semitones?: number,
  slide?: number
) {
  if (!semitones) return
  const end = t + len * s.beat
  const from = end - Math.min(slide ?? len, len) * s.beat
  param.setValueAtTime(base, from)
  param.exponentialRampToValueAtTime(base * Math.pow(2, semitones / 12), end)
}

// ----------------------------------------------------------------------------------- drums

const HIT_SENDS: Partial<Record<Hit['drum'], [reverb: number, echo: number]>> = {
  snare: [0.28, 0],
  roll: [0.15, 0],
  crash: [0.18, 0],
  open: [0.08, 0],
  reverse: [0.25, 0],
  impact: [0.3, 0],
  laser: [0.12, 0.35],
}

export function duck(s: Session, t: number) {
  const g = s.duck.gain
  g.setTargetAtTime(DUCK_FLOOR, t, 0.004)
  g.setTargetAtTime(1, t + DUCK_HOLD, DUCK_RETURN)
}

export function hit(s: Session, ev: Hit, t: number) {
  const buffer = s.kit[ev.drum]
  const source = s.ctx.createBufferSource()
  source.buffer = buffer
  // The reverse crash is two beats long at the song's tempo; at another tempo it is stretched
  // to fit, so it still peaks on the downbeat
  const rate = ev.drum === 'reverse' ? buffer.duration / (2 * s.beat) : (ev.rate ?? 1)
  source.playbackRate.value = rate
  const out = gainNode(s, ev.gain ?? 1)
  source.connect(out)
  const [reverb, echo] = HIT_SENDS[ev.drum] ?? [0, 0]
  route(s, out, ev.part, reverb, echo)
  source.start(t)
  s.track(source)
  source.addEventListener('ended', () => out.disconnect())
  if (ev.drum === 'kick') duck(s, t)

  // Choke, as on a drum machine: a kick cuts off the tail of the one before it, a hat the hat
  // before it. Without it a roll of sixteenth-note kicks piles seven tails on top of each other.
  const group = ev.drum === 'kick' ? 'kick' : ev.drum === 'hat' || ev.drum === 'open' ? 'hat' : null
  if (!group) return
  const previous = s.chokes.get(group)
  if (previous) {
    previous.out.gain.setTargetAtTime(0, t, 0.008)
    try {
      previous.source.stop(t + 0.06)
    } catch {
      // Already over
    }
  }
  s.chokes.set(group, { source, out })
}

// ------------------------------------------------------------------------------------ bass

export function sub(s: Session, ev: SubNote, t: number) {
  const f = midiToHz(ev.midi)
  const end = t + ev.len * s.beat
  const sine = osc(s, 'sine', f)
  glide(s, sine.frequency, f, t, ev.len, ev.glide, ev.slide)
  // A little drive gives the sine an overtone at three times its pitch, the part of the sub a
  // laptop speaker can actually play
  const amp = s.ctx.createGain()
  gate(amp.gain, t, ev.level ?? 0.8, 0.004, end, 0.012)
  sine
    .connect(shaper(s.ctx, 1.4))
    .connect(filter(s, 'lowpass', 200))
    .connect(amp)
  route(s, amp, 'sub')
  run(s, [sine], t, end, amp)
}

export function wobble(s: Session, ev: WobbleNote, t: number) {
  const f = midiToHz(ev.midi)
  const dur = ev.len * s.beat
  const end = t + dur

  // Two saws pulled apart and a square, like the Pocket Synth's two oscillators plus one
  const mix = gainNode(s, 0.42)
  const voices = [osc(s, 'sawtooth', f, -11), osc(s, 'sawtooth', f, 11), osc(s, 'square', f)]
  voices.forEach((v, i) => {
    glide(s, v.frequency, f, t, ev.len, ev.glide, ev.slide)
    if (i < 2) v.connect(mix)
    else v.connect(gainNode(s, 0.6)).connect(mix)
  })

  // The wobble itself: the filter's whole path through the note, worked out in advance from
  // the same function the knobs on the page read, at 400 points a second
  const lp = filter(s, 'lowpass', ev.lo ?? 65, ev.reso ?? 12)
  const points = Math.max(16, Math.ceil(dur * 400))
  const curve = new Float32Array(points)
  for (let i = 0; i < points; i++) curve[i] = wobbleCutoff(ev, (i / (points - 1)) * ev.len)
  lp.frequency.setValueCurveAtTime(curve, t, dur)

  // Driven after the filter, so even a closed filter leaves a growl of harmonics, then the
  // lows taken out: the sub has them
  const presence = filter(s, 'peaking', 1100, 0.9)
  presence.gain.value = 3
  const amp = s.ctx.createGain()
  gate(amp.gain, t, ev.level ?? 0.5, 0.003, end, 0.015)
  mix
    .connect(lp)
    .connect(shaper(s.ctx, ev.drive ?? 5, 0.15))
    .connect(filter(s, 'highpass', 95))
    .connect(presence)
    .connect(amp)
  route(s, amp, 'wobble')
  run(s, voices, t, end, amp)
}

export function growl(s: Session, ev: GrowlNote, t: number) {
  const f = midiToHz(ev.midi)
  const dur = ev.len * s.beat
  const end = t + dur
  const ratio = ev.ratio ?? 1
  const [fmFrom, fmTo] = ev.fm ?? [1, 1]

  const carrier = osc(s, 'sawtooth', f)
  const carrier2 = osc(s, 'square', f, 9)
  const mod = osc(s, 'sine', f * ratio)
  for (const [node, base] of [
    [carrier, f],
    [carrier2, f],
    [mod, f * ratio],
  ] as const) {
    glide(s, node.frequency, base, t, ev.len, ev.glide, ev.slide)
  }

  // FM: the modulator moves the carriers' pitch by up to `index` times its own frequency
  const depth = s.ctx.createGain()
  depth.gain.setValueAtTime(fmFrom * f * ratio, t)
  depth.gain.linearRampToValueAtTime(fmTo * f * ratio, end)
  mod.connect(depth)
  depth.connect(carrier.frequency)
  depth.connect(carrier2.frequency)

  const source = gainNode(s, 0.5)
  carrier.connect(source)
  carrier2.connect(gainNode(s, 0.5)).connect(source)
  const grit = shaper(s.ctx, 2.5)
  source.connect(grit)

  // The mouth: three band-pass filters on the formants of each vowel in turn, gliding between
  // them, beside a dark copy of the sound for its body
  const post = gainNode(s, 1)
  grit
    .connect(filter(s, 'lowpass', 260, 0))
    .connect(gainNode(s, 0.55))
    .connect(post)
  const times = vowelTimes(ev.vowels.length)
  const qs = [6, 9, 10]
  const levels = [2.4, 1.8, 0.8]
  for (let k = 0; k < 3; k++) {
    const band = filter(s, 'bandpass', FORMANTS[ev.vowels[0]][k], qs[k])
    band.frequency.setValueAtTime(FORMANTS[ev.vowels[0]][k], t)
    for (let i = 1; i < ev.vowels.length; i++) {
      band.frequency.setValueAtTime(FORMANTS[ev.vowels[i - 1]][k], t + times[i - 1] * dur)
      band.frequency.linearRampToValueAtTime(FORMANTS[ev.vowels[i]][k], t + times[i] * dur)
    }
    grit.connect(band).connect(gainNode(s, levels[k])).connect(post)
  }

  const amp = s.ctx.createGain()
  const level = ev.level ?? 0.5
  if (ev.stutter) {
    // Chopped: on for the first two thirds of each piece
    const piece = s.beat / ev.stutter
    amp.gain.setValueAtTime(0, t)
    for (let at = t; at < end - 0.002; at += piece) {
      amp.gain.setValueAtTime(0, at)
      amp.gain.linearRampToValueAtTime(level, at + 0.002)
      amp.gain.setValueAtTime(level, Math.min(end, at + piece * 0.66))
      amp.gain.linearRampToValueAtTime(0, Math.min(end, at + piece * 0.66) + 0.004)
    }
  } else {
    gate(amp.gain, t, level, 0.003, end, 0.015)
  }
  post
    .connect(shaper(s.ctx, ev.drive ?? 7, 0.2))
    .connect(filter(s, 'highpass', 110))
    .connect(filter(s, 'lowpass', 9000))
    .connect(amp)
  route(s, amp, 'growl', 0.04)
  run(s, [carrier, carrier2, mod], t, end, amp)
}

export function screech(s: Session, ev: ScreechNote, t: number) {
  const f = midiToHz(ev.midi)
  const dur = ev.len * s.beat
  const end = t + dur
  const c1 = osc(s, 'sawtooth', f)
  const c2 = osc(s, 'sawtooth', f * 2, 7)
  const mod = osc(s, 'sine', f * 1.5)
  for (const [node, base] of [
    [c1, f],
    [c2, f * 2],
    [mod, f * 1.5],
  ] as const) {
    glide(s, node.frequency, base, t, ev.len, ev.glide, ev.slide)
  }
  const depth = gainNode(s, f * 1.5 * 1.8)
  mod.connect(depth)
  depth.connect(c1.frequency)
  depth.connect(c2.frequency)

  const sources: AudioScheduledSourceNode[] = [c1, c2, mod]
  if (ev.vib) {
    const lfo = osc(s, 'sine', ev.vib)
    const vibDepth = s.ctx.createGain()
    vibDepth.gain.setValueAtTime(0, t)
    vibDepth.gain.linearRampToValueAtTime(35, t + Math.min(dur, 0.25))
    lfo.connect(vibDepth)
    vibDepth.connect(c1.detune)
    vibDepth.connect(c2.detune)
    sources.push(lfo)
  }

  const mix = gainNode(s, 0.45)
  c1.connect(mix)
  c2.connect(gainNode(s, 0.4)).connect(mix)
  const band = filter(s, 'bandpass', 1500, 1.8)
  band.frequency.setValueAtTime(1500, t)
  band.frequency.exponentialRampToValueAtTime(3600, end)
  const scream = shaper(s.ctx, 9, 0.1)
  mix.connect(band).connect(gainNode(s, 3)).connect(scream)
  mix
    .connect(filter(s, 'highpass', 900))
    .connect(gainNode(s, 0.5))
    .connect(scream)

  const amp = s.ctx.createGain()
  gate(amp.gain, t, ev.level ?? 0.3, 0.004, end, 0.03)
  scream
    .connect(filter(s, 'lowpass', 8500))
    .connect(filter(s, 'highpass', 350))
    .connect(amp)
  route(s, amp, 'screech', 0.12, 0.22)
  run(s, sources, t, end, amp)
}

// ----------------------------------------------------------------------------------- keys

// The Pocket Synth's own voice (app/synth/engine.ts, makeVoice), playing its own presets:
// two detuned oscillators, a low-pass filter with its own envelope and LFO, an amplitude
// envelope, and the preset's echo and reverb.
export function keys(s: Session, ev: KeysNote, t: number) {
  const sound = PRESETS.find((p) => p.name === ev.sound)!.sound
  const duration = ev.len * s.beat
  const attack = Math.max(sound.attack, 0.002)
  const decayTc = Math.max(sound.decay, 0.01) / 3
  const releaseTc = Math.max(sound.release, 0.01) / 5
  const peak = ev.level ?? 0.3

  for (const midi of ev.notes) {
    const lp = filter(s, 'lowpass', cutoffHz(sound.cutoff), sound.resonance)
    const amp = s.ctx.createGain()
    const sources: AudioScheduledSourceNode[] = []
    const tunings = sound.detune > 0 ? [-sound.detune, sound.detune] : [0]
    for (const cents of tunings) {
      const o = osc(s, sound.wave, midiToHz(midi), cents)
      o.connect(gainNode(s, tunings.length > 1 ? 0.7 : 1)).connect(lp)
      sources.push(o)
    }
    if (sound.lfoDepth > 0) {
      const lfo = osc(s, 'sine', sound.lfoRate)
      lfo.connect(gainNode(s, sound.lfoDepth * 2400)).connect(lp.detune)
      sources.push(lfo)
    }
    const shape = (param: AudioParam, top: number) => {
      param.setValueAtTime(0, t)
      if (duration < attack) {
        param.linearRampToValueAtTime((top * duration) / attack, t + duration)
      } else {
        param.linearRampToValueAtTime(top, t + attack)
        param.setTargetAtTime(top * sound.sustain, t + attack, decayTc)
      }
      param.setTargetAtTime(0, t + duration, releaseTc)
    }
    shape(amp.gain, peak)
    shape(lp.detune, sound.envAmount * 4800)
    lp.connect(amp)
    route(s, amp, 'keys', sound.reverb * 0.8, sound.echo)
    run(s, sources, t, t + duration + releaseTc * 7 - TAIL, amp)
  }
}

export function vox(s: Session, ev: VoxNote, t: number) {
  const f = midiToHz(ev.midi)
  const dur = ev.len * s.beat
  const end = t + dur
  const a = osc(s, 'sawtooth', f, -6)
  const b = osc(s, 'sawtooth', f, 6)
  glide(s, a.frequency, f, t, ev.len, ev.glide)
  glide(s, b.frequency, f, t, ev.len, ev.glide)
  // Vibrato that arrives after the note has started, the way a singer's does
  const lfo = osc(s, 'sine', 5.2)
  const vib = s.ctx.createGain()
  vib.gain.setValueAtTime(0, t)
  vib.gain.setValueAtTime(0, t + Math.min(0.15, dur / 2))
  vib.gain.linearRampToValueAtTime(22, t + Math.min(0.5, dur))
  lfo.connect(vib)
  vib.connect(a.detune)
  vib.connect(b.detune)

  const src = gainNode(s, 0.5)
  a.connect(src)
  b.connect(src)
  const post = gainNode(s, 1)
  const times = vowelTimes(ev.vowels.length)
  // A smaller voice than the growl's: every formant a little higher
  const scale = 1.12
  const qs = [9, 12, 13]
  const levels = [2.6, 1.5, 0.8]
  for (let k = 0; k < 3; k++) {
    const band = filter(s, 'bandpass', FORMANTS[ev.vowels[0]][k] * scale, qs[k])
    band.frequency.setValueAtTime(FORMANTS[ev.vowels[0]][k] * scale, t)
    for (let i = 1; i < ev.vowels.length; i++) {
      band.frequency.setValueAtTime(FORMANTS[ev.vowels[i - 1]][k] * scale, t + times[i - 1] * dur)
      band.frequency.linearRampToValueAtTime(FORMANTS[ev.vowels[i]][k] * scale, t + times[i] * dur)
    }
    src.connect(band).connect(gainNode(s, levels[k])).connect(post)
  }
  const amp = s.ctx.createGain()
  gate(amp.gain, t, ev.level ?? 0.3, 0.03, end, 0.08)
  post
    .connect(shaper(s.ctx, 1.5))
    .connect(filter(s, 'highpass', 180))
    .connect(amp)
  route(s, amp, 'keys', 0.35, 0.22)
  run(s, [a, b, lfo], t, end, amp)
}

// -------------------------------------------------------------------------------- effects

function noiseSource(s: Session) {
  const source = s.ctx.createBufferSource()
  source.buffer = s.noise
  source.loop = true
  return source
}

export function riser(s: Session, ev: Riser, t: number) {
  const end = t + ev.len * s.beat
  const source = noiseSource(s)
  const band = filter(s, 'bandpass', ev.from, 1.6)
  band.frequency.setValueAtTime(ev.from, t)
  band.frequency.exponentialRampToValueAtTime(ev.to, end)
  const amp = s.ctx.createGain()
  amp.gain.setValueAtTime(ev.gain[0], t)
  amp.gain.linearRampToValueAtTime(ev.gain[1], end - 0.01)
  amp.gain.linearRampToValueAtTime(0, end)
  source.connect(band).connect(amp)
  route(s, amp, 'fx', 0.4)
  run(s, [source], t, end, amp)
}

export function siren(s: Session, ev: Siren, t: number) {
  const end = t + ev.len * s.beat
  const from = midiToHz(ev.from)
  const to = midiToHz(ev.to)
  const sources = [osc(s, 'sawtooth', from, -15), osc(s, 'sawtooth', from, 15)]
  const lp = filter(s, 'lowpass', 900, 3)
  lp.frequency.setValueAtTime(900, t)
  lp.frequency.exponentialRampToValueAtTime(7000, end)
  const amp = s.ctx.createGain()
  amp.gain.setValueAtTime(ev.gain[0], t)
  amp.gain.linearRampToValueAtTime(ev.gain[1], end - 0.01)
  amp.gain.linearRampToValueAtTime(0, end)
  for (const o of sources) {
    o.frequency.setValueAtTime(from, t)
    o.frequency.exponentialRampToValueAtTime(to, end)
    o.connect(lp)
  }
  lp.connect(amp)
  route(s, amp, 'fx', 0.3)
  run(s, sources, t, end, amp)
}

export function fall(s: Session, ev: Fall, t: number) {
  const end = t + ev.len * s.beat
  const source = noiseSource(s)
  const band = filter(s, 'bandpass', 6000, 1.4)
  band.frequency.setValueAtTime(6000, t)
  band.frequency.exponentialRampToValueAtTime(220, end)
  const amp = s.ctx.createGain()
  amp.gain.setValueAtTime(ev.gain, t)
  amp.gain.linearRampToValueAtTime(0, end)
  source.connect(band).connect(amp)
  route(s, amp, 'fx', 0.5)
  run(s, [source], t, end, amp)
}

export function sweep(s: Session, ev: Sweep, t: number) {
  const end = t + ev.len * s.beat
  for (const node of s.keysFilters[ev.filter]) {
    node.frequency.cancelScheduledValues(t)
    node.frequency.setValueAtTime(ev.from, t)
    node.frequency.exponentialRampToValueAtTime(ev.to, end)
  }
}

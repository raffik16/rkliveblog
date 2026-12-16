// The mixer. The master chain is built once; a session (the buses, sends and channels one
// playback runs through) is built every time the song starts or jumps, and torn down when it
// stops, which is how every echo and held note is silenced at once.
//
//   voices ─> channel (mute) ─┬─ drums: kick, snare, hats ──────────────────────────┐
//                             └─ music: sub, bass, keys, fx ─> duck (sidechain) ────┤
//            reverb send ─> convolver ─> duck                                        │
//            echo send ─> dotted-eighth delay ⟲ ─> duck                              │
//                                                                                    ▼
//   session out ─> master: gate ─> DJ filter ─> crush ─> glue ─> limiter ─> clip ─> volume ─> out
//                    ▲ (and the knobs' own echo and reverb, fed from the session out)

import { CLIP_RANGE, softClipCurve } from '../../synth/engine'
import * as play from './instruments'
import type { Kit } from './kit'
import { noiseBuffer } from './kit'
import { PARTS, type Channel, type Ev, type Part } from './events'

/** The MIX knobs */
export interface Mix {
  /** 0..1: below the middle a low-pass closes in, above it a high-pass rises */
  filter: number
  /** 0..1, the DJ filter's resonance */
  reso: number
  /** 0..1, how much of the whole mix goes into the echo */
  echo: number
  /** 0..1, how much of the whole mix goes into the reverb */
  reverb: number
  /** 0..1: off, then from 10 bits down to 2 */
  crush: number
  /** 0 off, then 1/4, 1/8, 1/16, 1/32: chops the whole mix in time */
  gate: number
  /** Beats per minute */
  tempo: number
  /** 0..1 */
  volume: number
}

export const TEMPO = 140

export const INITIAL_MIX: Mix = {
  filter: 0.5,
  reso: 0.2,
  echo: 0,
  reverb: 0,
  crush: 0,
  gate: 0,
  tempo: TEMPO,
  volume: 0.85,
}

// The DJ filter does nothing this close to the middle of its knob
const FILTER_DEAD = 0.03
// What the limiter hands on is set a little under full scale, so the loudest moments of the
// drop reach the soft clipper's knee and only just bend
const OUTPUT_LEVEL = 1
// How much the glue compressor's output is lifted before the limiter
const MAKEUP = 1.2

export const djLowpass = (filter: number) =>
  filter < 0.5 - FILTER_DEAD ? 20000 * Math.pow(220 / 20000, (0.5 - filter) / 0.5) : 20000
export const djHighpass = (filter: number) =>
  filter > 0.5 + FILTER_DEAD ? 20 * Math.pow(3500 / 20, (filter - 0.5) / 0.5) : 20

/** Bits the crusher leaves, or 0 for off */
export const crushBits = (crush: number) => (crush < 0.02 ? 0 : Math.round(10 - crush * 8))

export const GATE_RATES = [0, 1, 2, 4, 8] // pieces per beat: off, 1/4, 1/8, 1/16, 1/32
export const GATE_NAMES = ['Off', '1/4', '1/8', '1/16', '1/32']

function crushCurve(bits: number) {
  const points = 4096
  const steps = Math.pow(2, bits - 1)
  const curve = new Float32Array(points)
  for (let i = 0; i < points; i++) {
    const x = (i / (points - 1)) * 2 - 1
    curve[i] = Math.round(x * steps) / steps
  }
  return curve
}

export interface Master {
  /** Where a session plays into */
  input: GainNode
  /** The gate: the scheduler chops it in time while the GATE knob is up */
  gate: GainNode
  analyser: AnalyserNode
  apply(mix: Mix, old: Mix | null): void
}

export function buildMaster(ctx: BaseAudioContext, room: AudioBuffer, mix: Mix): Master {
  const input = ctx.createGain()
  const gate = ctx.createGain()
  input.connect(gate)

  // The knobs' echo and reverb take the whole mix, drums and all, so a turn of ECHO on the
  // last snare of a phrase throws it into the next one
  const echoSend = ctx.createGain()
  const delay = ctx.createDelay(2)
  const feedback = ctx.createGain()
  feedback.gain.value = 0.5
  const echoTone = ctx.createBiquadFilter()
  echoTone.type = 'bandpass'
  echoTone.frequency.value = 1400
  echoTone.Q.value = 0.5
  input.connect(echoSend).connect(delay)
  delay.connect(feedback).connect(delay)
  delay.connect(echoTone).connect(gate)

  const reverbSend = ctx.createGain()
  const reverbHp = ctx.createBiquadFilter()
  reverbHp.type = 'highpass'
  reverbHp.frequency.value = 250
  const convolver = ctx.createConvolver()
  convolver.buffer = room
  input.connect(reverbSend).connect(reverbHp).connect(convolver).connect(gate)

  const low = ctx.createBiquadFilter()
  low.type = 'lowpass'
  const high = ctx.createBiquadFilter()
  high.type = 'highpass'

  // The crusher rounds every sample to one of a few levels. It is given half the signal and
  // its output doubled, so a loud mix is crushed rather than clipped.
  const crushIn = ctx.createGain()
  crushIn.gain.value = 0.5
  const crush = ctx.createWaveShaper()
  const crushOut = ctx.createGain()
  crushOut.gain.value = 2

  // Glue: gentle compression over the whole mix, the thing that makes the parts sound like one
  // record. Then a limiter for the peaks and the Pocket Synth's soft clipper for what gets past.
  const glue = ctx.createDynamicsCompressor()
  glue.threshold.value = -14
  glue.knee.value = 10
  glue.ratio.value = 2.5
  glue.attack.value = 0.01
  glue.release.value = 0.16
  const makeup = ctx.createGain()
  makeup.gain.value = MAKEUP
  const limiter = ctx.createDynamicsCompressor()
  limiter.threshold.value = -3
  limiter.knee.value = 2
  limiter.ratio.value = 20
  limiter.attack.value = 0.002
  limiter.release.value = 0.1
  const trim = ctx.createGain()
  trim.gain.value = OUTPUT_LEVEL / CLIP_RANGE
  const clip = ctx.createWaveShaper()
  clip.curve = softClipCurve()
  clip.oversample = '2x'
  const analyser = ctx.createAnalyser()
  analyser.fftSize = 2048
  analyser.smoothingTimeConstant = 0.7
  const volume = ctx.createGain()

  gate.connect(low).connect(high).connect(crushIn).connect(crush).connect(crushOut)
  crushOut.connect(glue).connect(makeup).connect(limiter).connect(trim).connect(clip)
  clip.connect(analyser)
  clip.connect(volume).connect(ctx.destination)

  let bits = -1
  const apply = (next: Mix, old: Mix | null) => {
    const now = ctx.currentTime
    const glide = (param: AudioParam, value: number) => param.setTargetAtTime(value, now, 0.02)
    const changed = (key: keyof Mix) => !old || old[key] !== next[key]
    if (changed('filter') || changed('reso')) {
      const q = next.reso * 14
      glide(low.frequency, djLowpass(next.filter))
      glide(high.frequency, djHighpass(next.filter))
      glide(low.Q, next.filter < 0.5 - FILTER_DEAD ? q : 0)
      glide(high.Q, next.filter > 0.5 + FILTER_DEAD ? q : 0)
    }
    if (changed('echo')) glide(echoSend.gain, next.echo * 0.9)
    if (changed('reverb')) glide(reverbSend.gain, next.reverb * 1.2)
    if (changed('tempo')) glide(delay.delayTime, (60 / next.tempo) * 0.75)
    if (changed('volume')) glide(volume.gain, next.volume * next.volume * 1.15)
    const nextBits = crushBits(next.crush)
    if (nextBits !== bits) {
      bits = nextBits
      crush.curve = bits ? crushCurve(bits) : null
    }
  }
  apply(mix, null)
  return { input, gate, analyser, apply }
}

/** A channel's three ways in: straight to its bus, into the reverb, into the echo */
export interface ChannelIn {
  dry: AudioNode
  reverb: AudioNode
  echo: AudioNode
  /** The gains that mute it */
  mutes: GainNode[]
}

export interface Session {
  ctx: BaseAudioContext
  kit: Kit
  noise: AudioBuffer
  /** Seconds per beat, at the tempo this session is being scheduled at */
  beat: number
  out: GainNode
  duck: GainNode
  channels: Record<Channel, ChannelIn>
  /** The keys' build-up filters, on each of their three ways in */
  keysFilters: { lp: BiquadFilterNode[]; hp: BiquadFilterNode[] }
  echoDelay: DelayNode
  /** The last kick and the last hat, which the next one cuts off */
  chokes: Map<string, { source: AudioBufferSourceNode; out: GainNode }>
  track(source: AudioScheduledSourceNode): void
  /** Stop every source it started, from `time` */
  close(time: number): void
}

const DRUMS: Channel[] = ['kick', 'snare', 'hats']

// The mix: each channel's level, measured into place by rendering the song offline. The
// wobble, growl and screech sit well above where their loudness meters say they should,
// because ears are most sensitive in the middle of the range and least to the sub.
export const LEVEL: Record<Channel, number> = {
  kick: 0.38,
  snare: 0.6,
  hats: 0.53,
  sub: 0.27,
  wobble: 0.76,
  growl: 0.84,
  screech: 0.68,
  keys: 0.76,
  fx: 0.38,
}

let sharedNoise: { ctx: BaseAudioContext; buffer: AudioBuffer } | null = null

export function createSession(
  ctx: BaseAudioContext,
  dest: AudioNode,
  kit: Kit,
  room: AudioBuffer,
  tempo: number,
  muted: ReadonlySet<Channel>
): Session {
  if (sharedNoise?.ctx !== ctx) sharedNoise = { ctx, buffer: noiseBuffer(ctx, 2) }
  const beat = 60 / tempo
  const out = ctx.createGain()
  out.connect(dest)

  const drumBus = ctx.createGain()
  drumBus.connect(out)
  const musicBus = ctx.createGain()
  const duck = ctx.createGain()
  musicBus.connect(duck).connect(out)

  const reverbIn = ctx.createGain()
  const reverbHp = ctx.createBiquadFilter()
  reverbHp.type = 'highpass'
  reverbHp.frequency.value = 180
  const convolver = ctx.createConvolver()
  convolver.buffer = room
  reverbIn.connect(reverbHp).connect(convolver).connect(duck)

  // The Pocket Synth's echo: three sixteenths (a dotted eighth), feeding back at 0.42
  const echoIn = ctx.createGain()
  const echoDelay = ctx.createDelay(2)
  echoDelay.delayTime.value = beat * 0.75
  const feedback = ctx.createGain()
  feedback.gain.value = 0.42
  const echoTone = ctx.createBiquadFilter()
  echoTone.type = 'highpass'
  echoTone.frequency.value = 250
  echoIn.connect(echoDelay)
  echoDelay.connect(feedback).connect(echoDelay)
  echoDelay.connect(echoTone).connect(duck)

  const keysFilters = { lp: [] as BiquadFilterNode[], hp: [] as BiquadFilterNode[] }
  const makeIn = (channel: Channel, dest: AudioNode, mutes: GainNode[]) => {
    const mute = ctx.createGain()
    mute.gain.value = muted.has(channel) ? 0 : LEVEL[channel]
    mute.connect(dest)
    mutes.push(mute)
    if (channel !== 'keys') return mute
    // The keys go through a high-pass and a low-pass that the arrangement sweeps
    const hp = ctx.createBiquadFilter()
    hp.type = 'highpass'
    hp.frequency.value = 20
    const lp = ctx.createBiquadFilter()
    lp.type = 'lowpass'
    lp.frequency.value = 20000
    hp.connect(lp).connect(mute)
    keysFilters.hp.push(hp)
    keysFilters.lp.push(lp)
    return hp
  }

  const channels = {} as Record<Channel, ChannelIn>
  for (const channel of [...PARTS, 'fx'] as Channel[]) {
    const mutes: GainNode[] = []
    channels[channel] = {
      dry: makeIn(channel, DRUMS.includes(channel) ? drumBus : musicBus, mutes),
      reverb: makeIn(channel, reverbIn, mutes),
      echo: makeIn(channel, echoIn, mutes),
      mutes,
    }
  }

  const sources = new Set<AudioScheduledSourceNode>()
  return {
    ctx,
    kit,
    noise: sharedNoise.buffer,
    beat,
    out,
    duck,
    channels,
    keysFilters,
    echoDelay,
    chokes: new Map(),
    track(source) {
      sources.add(source)
      source.addEventListener('ended', () => sources.delete(source))
    },
    close(time) {
      for (const source of sources) {
        try {
          source.stop(time)
        } catch {
          // Already stopped
        }
      }
      sources.clear()
    },
  }
}

export function setMute(session: Session, part: Part, muted: boolean) {
  const now = session.ctx.currentTime
  for (const g of session.channels[part].mutes) {
    g.gain.setTargetAtTime(muted ? 0 : LEVEL[part], now, 0.012)
  }
}

/** Play one event of the song at `time` */
export function schedule(session: Session, ev: Ev, time: number) {
  switch (ev.kind) {
    case 'hit':
      return play.hit(session, ev, time)
    case 'sub':
      return play.sub(session, ev, time)
    case 'wobble':
      return play.wobble(session, ev, time)
    case 'growl':
      return play.growl(session, ev, time)
    case 'screech':
      return play.screech(session, ev, time)
    case 'keys':
      return play.keys(session, ev, time)
    case 'vox':
      return play.vox(session, ev, time)
    case 'riser':
      return play.riser(session, ev, time)
    case 'siren':
      return play.siren(session, ev, time)
    case 'fall':
      return play.fall(session, ev, time)
    case 'sweep':
      return play.sweep(session, ev, time)
  }
}

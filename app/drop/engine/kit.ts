// The drums and one-shot effects of the song, synthesized in code. Each is rendered once with
// OfflineAudioContext when the page loads and played back as a buffer, so a snare costs one
// node per hit instead of a dozen. There are no audio files.

export type DrumName =
  | 'kick'
  | 'snare'
  | 'roll'
  | 'hat'
  | 'open'
  | 'crash'
  | 'reverse'
  | 'impact'
  | 'laser'

export type Kit = Record<DrumName, AudioBuffer>

type OfflineCtor = typeof OfflineAudioContext

function offline(sampleRate: number, seconds: number, channels = 1) {
  const Ctor =
    window.OfflineAudioContext ||
    (window as unknown as { webkitOfflineAudioContext?: OfflineCtor }).webkitOfflineAudioContext
  return new Ctor(channels, Math.ceil(sampleRate * seconds), sampleRate)
}

// startRendering() returns a promise everywhere current; older Safari only fires oncomplete
function render(ctx: OfflineAudioContext): Promise<AudioBuffer> {
  return new Promise((resolve, reject) => {
    ctx.oncomplete = (e) => resolve(e.renderedBuffer)
    const promise = ctx.startRendering() as Promise<AudioBuffer> | undefined
    promise?.then(resolve, reject)
  })
}

/** Seconds of white noise */
export function noiseBuffer(ctx: BaseAudioContext, seconds: number, channels = 1) {
  const buffer = ctx.createBuffer(channels, Math.floor(ctx.sampleRate * seconds), ctx.sampleRate)
  for (let c = 0; c < channels; c++) {
    const data = buffer.getChannelData(c)
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1
  }
  return buffer
}

const curves = new Map<string, Float32Array<ArrayBuffer>>()

/**
 * A distortion curve: tanh, which squashes peaks smoothly and adds harmonics, scaled so full
 * scale in is full scale out. `bias` tilts it, which adds the even harmonics that make a sound
 * grind rather than buzz.
 */
export function driveCurve(drive: number, bias = 0) {
  const key = `${drive.toFixed(2)}|${bias.toFixed(2)}`
  const cached = curves.get(key)
  if (cached) return cached
  const points = 2049
  const curve = new Float32Array(points)
  const shape = (x: number) => Math.tanh(drive * (x + bias)) - Math.tanh(drive * bias)
  const peak = Math.max(Math.abs(shape(1)), Math.abs(shape(-1)))
  for (let i = 0; i < points; i++) curve[i] = shape((i / (points - 1)) * 2 - 1) / peak
  curves.set(key, curve)
  return curve
}

export function shaper(ctx: BaseAudioContext, drive: number, bias = 0) {
  const node = ctx.createWaveShaper()
  node.curve = driveCurve(drive, bias)
  node.oversample = '2x'
  return node
}

function filter(ctx: BaseAudioContext, type: BiquadFilterType, frequency: number, q = 0.7) {
  const node = ctx.createBiquadFilter()
  node.type = type
  node.frequency.value = frequency
  node.Q.value = q
  return node
}

function noise(ctx: OfflineAudioContext, seconds: number) {
  const source = ctx.createBufferSource()
  source.buffer = noiseBuffer(ctx, seconds)
  return source
}

// A small room baked into the snare, so it has a body of its own before the song's reverb
function smallRoom(ctx: BaseAudioContext, seconds: number) {
  const length = Math.floor(ctx.sampleRate * seconds)
  const buffer = ctx.createBuffer(1, length, ctx.sampleRate)
  const data = buffer.getChannelData(0)
  for (let i = 0; i < length; i++) data[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / length, 4)
  return buffer
}

function normalize(buffer: AudioBuffer, peak = 1) {
  let max = 0
  for (let c = 0; c < buffer.numberOfChannels; c++) {
    const data = buffer.getChannelData(c)
    for (let i = 0; i < data.length; i++) max = Math.max(max, Math.abs(data[i]))
  }
  if (max === 0) return buffer
  for (let c = 0; c < buffer.numberOfChannels; c++) {
    const data = buffer.getChannelData(c)
    for (let i = 0; i < data.length; i++) data[i] *= peak / max
  }
  return buffer
}

// A sine that falls from a click to a thud, driven into a rounder square: the punch is the fall
// in pitch, the weight is the 45 Hz it lands on.
async function kick(sr: number) {
  const ctx = offline(sr, 0.75)
  const t = 0.001
  const body = ctx.createOscillator()
  body.frequency.setValueAtTime(420, t)
  body.frequency.exponentialRampToValueAtTime(120, t + 0.025)
  body.frequency.exponentialRampToValueAtTime(55, t + 0.1)
  body.frequency.exponentialRampToValueAtTime(43, t + 0.55)
  const bodyAmp = ctx.createGain()
  bodyAmp.gain.setValueAtTime(0, 0)
  bodyAmp.gain.linearRampToValueAtTime(1, t + 0.002)
  bodyAmp.gain.setValueAtTime(1, t + 0.07)
  bodyAmp.gain.setTargetAtTime(0, t + 0.07, 0.12)
  const drive = shaper(ctx, 2.4)
  body.connect(bodyAmp).connect(drive).connect(ctx.destination)
  body.start(t)

  // The beater: a few milliseconds of bright noise
  const click = noise(ctx, 0.03)
  const clickAmp = ctx.createGain()
  clickAmp.gain.setValueAtTime(0.55, t)
  clickAmp.gain.setTargetAtTime(0, t, 0.004)
  click
    .connect(filter(ctx, 'highpass', 1800))
    .connect(clickAmp)
    .connect(ctx.destination)
  click.start(t)

  return normalize(await render(ctx), 1)
}

// Three layers: a pitched body, a long hiss of noise and a clap (three quick bursts), driven
// together and given a small room. It is the loudest thing in the song after the kick.
async function snare(sr: number, long: boolean) {
  const ctx = offline(sr, long ? 1.1 : 0.35)
  const t = 0.001
  const bus = ctx.createGain()
  const drive = shaper(ctx, long ? 2.2 : 1.6)
  bus.connect(drive)

  const tones: [type: OscillatorType, from: number, to: number, level: number, tc: number][] = [
    ['triangle', 240, 180, 1, 0.05],
    ['sine', 360, 300, 0.45, 0.03],
  ]
  for (const [type, from, to, level, tc] of tones) {
    const osc = ctx.createOscillator()
    osc.type = type
    osc.frequency.setValueAtTime(from, t)
    osc.frequency.exponentialRampToValueAtTime(to, t + 0.04)
    const amp = ctx.createGain()
    amp.gain.setValueAtTime(level, t)
    amp.gain.setTargetAtTime(0, t, tc)
    osc.connect(amp).connect(bus)
    osc.start(t)
  }

  const hiss = noise(ctx, long ? 1 : 0.3)
  const hissAmp = ctx.createGain()
  hissAmp.gain.setValueAtTime(0.9, t)
  hissAmp.gain.setTargetAtTime(0.3, t, 0.025)
  hissAmp.gain.setTargetAtTime(0, t + 0.04, long ? 0.15 : 0.04)
  const presence = filter(ctx, 'peaking', 5000, 0.8)
  presence.gain.value = 6
  hiss
    .connect(filter(ctx, 'highpass', 800))
    .connect(presence)
    .connect(hissAmp)
    .connect(bus)
  hiss.start(t)

  if (long) {
    const clap = noise(ctx, 0.5)
    const clapAmp = ctx.createGain()
    clapAmp.gain.setValueAtTime(0, 0)
    for (const at of [0, 0.011, 0.022]) {
      clapAmp.gain.setValueAtTime(0.9, t + at)
      clapAmp.gain.setTargetAtTime(0.05, t + at, 0.003)
    }
    clapAmp.gain.setValueAtTime(0.7, t + 0.033)
    clapAmp.gain.setTargetAtTime(0, t + 0.033, 0.07)
    clap
      .connect(filter(ctx, 'bandpass', 1400, 1.3))
      .connect(clapAmp)
      .connect(bus)
    clap.start(t)

    const room = ctx.createConvolver()
    room.buffer = smallRoom(ctx, 0.6)
    const wet = ctx.createGain()
    wet.gain.value = 0.18
    drive.connect(room).connect(wet).connect(ctx.destination)
  }
  drive.connect(ctx.destination)
  return normalize(await render(ctx), long ? 1 : 0.8)
}

// Six square waves at unrelated frequencies, the recipe of the classic drum machines' hats,
// with only their highest harmonics let through: metal, not pitch.
const METAL = [205.3, 304.4, 369.6, 522.7, 540, 800]

async function metal(sr: number, seconds: number, decay: number, color: number, peak: number) {
  const ctx = offline(sr, seconds)
  const t = 0.001
  const bus = ctx.createGain()
  bus.gain.value = 0.25
  for (const hz of METAL) {
    const osc = ctx.createOscillator()
    osc.type = 'square'
    osc.frequency.value = hz * color
    osc.connect(bus)
    osc.start(t)
  }
  const hiss = noise(ctx, seconds)
  const hissAmp = ctx.createGain()
  hissAmp.gain.value = 0.5
  hiss.connect(hissAmp).connect(bus)
  hiss.start(t)

  const amp = ctx.createGain()
  amp.gain.setValueAtTime(0, 0)
  amp.gain.linearRampToValueAtTime(1, t + 0.001)
  amp.gain.setTargetAtTime(0, t + 0.002, decay)
  bus
    .connect(filter(ctx, 'bandpass', 9500, 0.8))
    .connect(filter(ctx, 'highpass', 6500))
    .connect(amp)
    .connect(ctx.destination)
  return normalize(await render(ctx), peak)
}

async function crash(sr: number) {
  const ctx = offline(sr, 3)
  const t = 0.001
  const bus = ctx.createGain()
  for (const hz of METAL) {
    const osc = ctx.createOscillator()
    osc.type = 'square'
    osc.frequency.value = hz * 1.47
    const g = ctx.createGain()
    g.gain.value = 0.12
    osc.connect(g).connect(bus)
    osc.start(t)
  }
  const hiss = noise(ctx, 3)
  hiss.connect(bus)
  hiss.start(t)
  const amp = ctx.createGain()
  amp.gain.setValueAtTime(0, 0)
  amp.gain.linearRampToValueAtTime(1, t + 0.004)
  amp.gain.setTargetAtTime(0.45, t + 0.004, 0.06)
  amp.gain.setTargetAtTime(0, t + 0.1, 0.65)
  bus
    .connect(filter(ctx, 'highpass', 2800))
    .connect(filter(ctx, 'peaking', 7000, 0.6))
    .connect(amp)
    .connect(ctx.destination)
  return normalize(await render(ctx), 1)
}

// The crash backwards, cut so it swells for exactly `seconds` and peaks at its last sample:
// scheduled to end on a downbeat, it sucks the song into the drop.
function reverse(crashBuffer: AudioBuffer, seconds: number, sr: number) {
  const length = Math.min(crashBuffer.length, Math.floor(seconds * sr))
  const out = new AudioBuffer({ length, sampleRate: sr, numberOfChannels: 1 })
  const from = crashBuffer.getChannelData(0)
  const to = out.getChannelData(0)
  for (let i = 0; i < length; i++) to[i] = from[length - 1 - i]
  // The last few milliseconds fade, so it ends on the swell and not on a click
  const fade = Math.floor(sr * 0.004)
  for (let i = 0; i < fade; i++) to[length - 1 - i] *= i / fade
  return out
}

// The hit at the top of every drop: a boom that falls an octave and a half under the sub, a
// burst of noise, and a room big enough to hear it fall into.
async function impact(sr: number) {
  const ctx = offline(sr, 4)
  const t = 0.001
  const boom = ctx.createOscillator()
  boom.frequency.setValueAtTime(140, t)
  boom.frequency.exponentialRampToValueAtTime(48, t + 0.25)
  boom.frequency.exponentialRampToValueAtTime(26, t + 2.5)
  const boomAmp = ctx.createGain()
  boomAmp.gain.setValueAtTime(1, t)
  boomAmp.gain.setTargetAtTime(0, t + 0.1, 0.75)
  boom.connect(boomAmp).connect(shaper(ctx, 1.8)).connect(ctx.destination)
  boom.start(t)

  const burst = noise(ctx, 1.5)
  const burstAmp = ctx.createGain()
  burstAmp.gain.setValueAtTime(0.6, t)
  burstAmp.gain.setTargetAtTime(0, t, 0.18)
  const dark = filter(ctx, 'lowpass', 2500)
  burst.connect(dark).connect(burstAmp).connect(ctx.destination)
  const room = ctx.createConvolver()
  room.buffer = smallRoom(ctx, 2.5)
  const wet = ctx.createGain()
  wet.gain.value = 0.25
  burstAmp.connect(room).connect(wet).connect(ctx.destination)
  burst.start(t)
  return normalize(await render(ctx), 1)
}

// A square wave falling from 3 kHz to nothing in a fifth of a second: pew
async function laser(sr: number) {
  const ctx = offline(sr, 0.4)
  const t = 0.001
  const osc = ctx.createOscillator()
  osc.type = 'square'
  osc.frequency.setValueAtTime(3200, t)
  osc.frequency.exponentialRampToValueAtTime(140, t + 0.22)
  const amp = ctx.createGain()
  amp.gain.setValueAtTime(0.9, t)
  amp.gain.setTargetAtTime(0, t + 0.04, 0.06)
  const band = filter(ctx, 'bandpass', 1800, 1.2)
  band.frequency.setValueAtTime(3000, t)
  band.frequency.exponentialRampToValueAtTime(400, t + 0.22)
  osc.connect(band).connect(shaper(ctx, 3)).connect(amp).connect(ctx.destination)
  osc.start(t)
  return normalize(await render(ctx), 1)
}

/** Every drum and one-shot, rendered at the given rate. `beat` is the length of a beat in seconds. */
export async function renderKit(sampleRate: number, beat: number): Promise<Kit> {
  const [kickB, snareB, rollB, hatB, openB, crashB, impactB, laserB] = await Promise.all([
    kick(sampleRate),
    snare(sampleRate, true),
    snare(sampleRate, false),
    metal(sampleRate, 0.15, 0.014, 1, 0.8),
    metal(sampleRate, 0.7, 0.11, 1, 0.8),
    crash(sampleRate),
    impact(sampleRate),
    laser(sampleRate),
  ])
  return {
    kick: kickB,
    snare: snareB,
    roll: rollB,
    hat: hatB,
    open: openB,
    crash: crashB,
    // Two beats of swell: the length of the silence before a drop
    reverse: reverse(crashB, beat * 2, sampleRate),
    impact: impactB,
    laser: laserB,
  }
}

// Plays the song live, on the same plan as the Pocket Synth's sequencer: a timer wakes every
// 25 ms, looks a little way ahead on the audio clock and schedules every sixteenth-note step
// that starts in that window at its exact time. The song is 1,024 steps.

import { roomImpulse } from '../../synth/engine'
import {
  channelOf,
  FORMANTS,
  isBass,
  VOWEL_ORDER,
  vowelAt,
  wobbleCutoff,
  wobbleRate,
  type Channel,
  type GrowlNote,
  type Part,
  type ScreechNote,
  type WobbleNote,
} from './events'
import { DUCK_FLOOR } from './instruments'
import { renderKit, type Kit } from './kit'
import {
  buildMaster,
  createSession,
  GATE_RATES,
  schedule,
  setMute,
  TEMPO,
  type Master,
  type Mix,
  type Session,
} from './session'
import { SONG, STEP_EVENTS, STEPS_PER_BLOCK, TOTAL_STEPS } from './song'

const LOOKAHEAD = 0.12
// A background tab's timers fire about once a second. Looking this far ahead keeps the song
// playing through that.
const HIDDEN_LOOKAHEAD = 1.6
const TICK_MS = 25
const ROOM_SECONDS = 2.4
// The last note's tail: the song counts as over this long after its last step
const END_TAIL = 4.5
// Jumps wait for the next bar line, so the song never lands off the beat
const STEPS_PER_BAR = 16
const KIT_RATE = 48000
// How long a drum lights its pad for
const HIT_LIGHT = 0.11
// A second of silence for older iPhones (see openSession). MP3, because iOS keeps compressed
// audio playing with the silent switch on but not uncompressed; a file, because the site's
// Content-Security-Policy does not allow media from blob URLs.
const SILENCE_URL = '/static/audio/silence.mp3'

export interface Readout {
  /** The bass voice sounding now, or null between notes */
  voice: 'wobble' | 'growl' | 'screech' | null
  /** Hz: the wobble's filter, the growl's second formant, the screech's band */
  cutoff: number
  /** Filter resonance, 0..1 of what the voices use */
  reso: number
  /** Wobble or chop rate in cycles per beat (0 for none) */
  rate: number
  drive: number
  /** FM index */
  fm: number
  /** 0..4 along VOWEL_ORDER */
  vowel: number
  /** MIDI note, glides included */
  note: number
  /** The sidechain: the music's level under the kick, 0..1 */
  duck: number
}

interface Played {
  ev: WobbleNote | GrowlNote | ScreechNote
  t0: number
  beat: number
}

type AudioSessionNavigator = Navigator & { audioSession?: { type: string } }
type AutoplayNavigator = Navigator & {
  userActivation?: { hasBeenActive: boolean }
  getAutoplayPolicy?: (type: 'audiocontext') => string
}

const isIOS = () =>
  /iP(hone|ad|od)/.test(navigator.userAgent) ||
  (navigator.maxTouchPoints > 1 && /Mac/.test(navigator.userAgent))

/** Glide a note's pitch the way the voice does: exponentially over the last `slide` beats */
function pitchAt(ev: Played['ev'], beats: number) {
  if (!ev.glide) return ev.midi
  const slide = Math.min(ev.slide ?? ev.len, ev.len)
  const into = beats - (ev.len - slide)
  if (into <= 0) return ev.midi
  return ev.midi + ev.glide * Math.min(1, into / slide)
}

export class DropEngine {
  private ctx: AudioContext | null = null
  private master: Master | null = null
  private room: AudioBuffer | null = null
  private kit: Kit | null = null
  private kitPromise: Promise<Kit> | null = null
  private session: Session | null = null
  private silence: HTMLAudioElement | null = null

  private mix: Mix
  private muted = new Set<Part>()
  private looping = false
  private playing = false
  /** Play as soon as the browser allows sound (see autoplay) */
  private waiting = false
  /** There has been a click, tap or key press, and the page starts a waiting song after one */
  private pressed = false
  /** Bumped by every play and stop, so a play still waiting for the kit knows it was cancelled */
  private token = 0
  private timer: ReturnType<typeof setInterval> | null = null
  /** The next step to schedule, counted from the start of the song */
  private step = 0
  private nextTime = 0
  private queued: number | null = null
  /** When the last step ends, once it has been scheduled */
  private ending: number | null = null

  private marks: { step: number; time: number }[] = []
  private lights: { channel: Channel; on: number; off: number }[] = []
  private played: Played[] = []
  private kicks: number[] = []

  /** The block Play starts from */
  cursor = 0
  /** Called when the song starts, stops or ends, and when the browser starts or stops its sound */
  onChange: (() => void) | null = null

  constructor(mix: Mix) {
    this.mix = mix
  }

  get analyser(): AnalyserNode | null {
    return this.master?.analyser ?? null
  }

  get isPlaying() {
    return this.playing
  }

  /** The song will start as soon as the browser allows sound, which may need a tap first */
  get isWaiting() {
    return this.waiting
  }

  private get beat() {
    return 60 / this.mix.tempo
  }

  private get stepSeconds() {
    return this.beat / 4
  }

  /** Render the drums. Call on arrival: it takes a moment, and needs no permission to make sound. */
  prepare() {
    this.kitPromise ??= renderKit(KIT_RATE, 60 / TEMPO).then(
      (kit) => (this.kit = kit),
      (error) => {
        // Not kept, so the next press of Play tries again
        this.kitPromise = null
        throw error
      }
    )
    return this.kitPromise
  }

  private changed() {
    this.onChange?.()
  }

  // ---------------------------------------------------------------------- starting audio

  // The same as the Pocket Synth (app/synth/engine.ts, openSession): on an iPhone the silent
  // switch mutes Web Audio unless the page says its sound is playback, like music.
  private openSession() {
    const session = (navigator as AudioSessionNavigator).audioSession
    if (session) {
      try {
        session.type = 'playback'
      } catch {
        // An early implementation that does not know the type: carry on
      }
      return
    }
    // Older versions of iOS have no audioSession. There, an <audio> element that is playing
    // puts the whole page in the playback category, so a loop of silence does the same job.
    if (!isIOS()) return
    const audio = new Audio(SILENCE_URL)
    audio.loop = true
    audio.preload = 'auto'
    audio.setAttribute('playsinline', '')
    audio.setAttribute('x-webkit-airplay', 'deny')
    this.silence = audio
  }

  // Everything here can run inside the click, tap or key press that called it, which is what
  // iOS needs: the context made and told to resume, and the silent track started, before
  // anything waits for anything
  private start(): AudioContext | null {
    if (!this.ctx) {
      const Ctor =
        window.AudioContext ||
        (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
      if (!Ctor) return null
      this.openSession()
      try {
        this.ctx = new Ctor()
      } catch {
        return null
      }
      this.ctx.addEventListener('statechange', this.stateChange)
      this.room = roomImpulse(this.ctx, ROOM_SECONDS)
      this.master = buildMaster(this.ctx, this.room, this.mix)
    }
    if (this.silence?.paused) this.silence.play().catch(() => {})
    if (this.ctx.state !== 'running') this.ctx.resume().catch(() => {})
    return this.ctx
  }

  // The browser started the sound, or stopped it (an iPhone does for a phone call). Started
  // without a press, it allowed autoplay: play. After a press, the press starts the song
  // itself (Drop.tsx), so a tap on PLAY is never taken as two.
  private stateChange = () => {
    if (this.waiting && !this.pressed && this.ctx?.state === 'running') this.play()
    else this.changed()
  }

  /** Call from every click, tap and key press: it is what lets the browser make sound */
  unlock() {
    this.pressed = true
    this.start()
  }

  /**
   * Play as soon as the browser lets the page make sound. Most only do after a click, tap or
   * key press on the page; the site's pages are one document, so a click on the way here
   * counts, and then the song starts now. Otherwise it waits for the first press anywhere.
   */
  autoplay() {
    if (this.playing) return
    this.waiting = true
    this.changed()
    // No press yet, so the answer is no (unless the browser says otherwise): don't ask. The
    // first tap makes the audio itself, the way iOS likes it.
    const { userActivation, getAutoplayPolicy } = navigator as AutoplayNavigator
    const allowed = getAutoplayPolicy?.call(navigator, 'audiocontext') === 'allowed'
    if (!allowed && userActivation && !userActivation.hasBeenActive) return
    if (this.start()?.state === 'running') this.play()
  }

  /** The tab is hidden. Playing, the song carries on (see HIDDEN_LOOKAHEAD); stopped, the clock rests. */
  sleep() {
    if (this.playing || !this.ctx) return
    this.silence?.pause()
    if (this.ctx?.state === 'running') this.ctx.suspend().catch(() => {})
  }

  wake() {
    if (this.ctx && this.ctx.state !== 'running') this.ctx.resume().catch(() => {})
  }

  // --------------------------------------------------------------------------- transport

  /** Start from the cursor's block */
  play() {
    this.waiting = false
    const ctx = this.start()
    if (!ctx || this.playing) return this.changed()
    const token = ++this.token
    this.playing = true
    this.changed()
    if (this.kit) return this.begin(ctx)
    this.prepare().then(
      () => {
        if (token === this.token) this.begin(ctx)
      },
      () => {
        // The drums could not be made: give the button back
        if (token !== this.token) return
        this.playing = false
        this.changed()
      }
    )
  }

  private begin(ctx: AudioContext) {
    this.step = this.cursor * STEPS_PER_BLOCK
    this.nextTime = ctx.currentTime + 0.06
    this.ending = null
    this.queued = null
    this.marks = []
    this.newSession(this.nextTime)
    this.timer = setInterval(this.tick, TICK_MS)
    this.tick()
  }

  stop() {
    if (!this.playing) return
    this.token++
    this.cursor = this.blockNow()
    this.halt()
  }

  private halt() {
    this.playing = false
    if (this.timer !== null) clearInterval(this.timer)
    this.timer = null
    if (this.ctx) this.endSession(this.session, this.ctx.currentTime)
    this.session = null
    this.marks = []
    this.lights = []
    this.played = []
    this.kicks = []
    this.queued = null
    this.ending = null
    if (this.ctx && this.master) {
      const g = this.master.gate.gain
      g.cancelScheduledValues(this.ctx.currentTime)
      g.setTargetAtTime(1, this.ctx.currentTime, 0.005)
    }
    this.changed()
  }

  /** Go to a block: at the next bar line while playing, or straight away while stopped */
  jump(block: number) {
    const target = Math.max(0, Math.min(SONG.length - 1, block))
    if (this.playing) this.queued = target
    else this.cursor = target
  }

  setLoop(on: boolean) {
    this.looping = on
  }

  setMute(part: Part, muted: boolean) {
    if (muted) this.muted.add(part)
    else this.muted.delete(part)
    if (this.session) setMute(this.session, part, muted)
  }

  setMix(mix: Mix) {
    const old = this.mix
    this.mix = mix
    if (!this.ctx || !this.master) return
    this.master.apply(mix, old)
    const now = this.ctx.currentTime
    if (mix.tempo !== old.tempo && this.session) {
      this.session.echoDelay.delayTime.setTargetAtTime(this.beat * 0.75, now, 0.1)
    }
    if (mix.gate === 0 && old.gate !== 0) {
      const g = this.master.gate.gain
      g.cancelScheduledValues(now)
      g.setTargetAtTime(1, now, 0.005)
    }
  }

  // A new session for each start and each jump. The old one fades out over a few
  // milliseconds at the moment the new one starts, its sources are stopped, and it is unhooked.
  private newSession(at: number) {
    const ctx = this.ctx!
    this.endSession(this.session, at)
    this.session = createSession(
      ctx,
      this.master!.input,
      this.kit!,
      this.room!,
      this.mix.tempo,
      this.muted
    )
  }

  private endSession(session: Session | null, at: number) {
    if (!session || !this.ctx) return
    session.out.gain.setTargetAtTime(0, at, 0.012)
    session.close(at + 0.08)
    const wait = Math.max(0, at - this.ctx.currentTime) * 1000 + 300
    setTimeout(() => session.out.disconnect(), wait)
  }

  private tick = () => {
    const ctx = this.ctx
    if (!ctx || !this.playing || !this.session) return
    const now = ctx.currentTime

    if (this.ending !== null) {
      if (now > this.ending + END_TAIL) this.finish()
      return
    }
    // After a stall (a suspended clock, a throttled timer) carry on from now, from the step
    // the song had got to, rather than firing every missed step in one burst
    if (this.nextTime < now - 0.25) this.nextTime = now + 0.05

    const ahead = document.hidden ? HIDDEN_LOOKAHEAD : LOOKAHEAD
    while (this.nextTime < now + ahead) {
      if (this.queued !== null && this.step % STEPS_PER_BAR === 0) {
        this.step = this.queued * STEPS_PER_BLOCK
        this.queued = null
        this.newSession(this.nextTime)
      }
      if (this.step >= TOTAL_STEPS) {
        this.ending = this.nextTime
        return
      }
      this.scheduleStep(this.step, this.nextTime)
      this.nextTime += this.stepSeconds
      this.step++
      // Looping: the end of a block goes back to its start
      if (this.looping && this.step % STEPS_PER_BLOCK === 0) this.step -= STEPS_PER_BLOCK
    }
  }

  private finish() {
    this.cursor = 0
    this.halt()
  }

  private scheduleStep(step: number, time: number) {
    const session = this.session!
    session.beat = this.beat
    const block = Math.floor(step / STEPS_PER_BLOCK)
    const local = step % STEPS_PER_BLOCK

    for (const ev of STEP_EVENTS[block][local]) {
      const t = time + (ev.at * 4 - local) * this.stepSeconds
      schedule(session, ev, t)
      const channel = channelOf(ev)
      if (channel && channel !== 'fx') {
        const length = 'len' in ev ? ev.len * this.beat : HIT_LIGHT
        this.lights.push({ channel, on: t, off: t + Math.max(length, 0.06) })
      }
      if (isBass(ev)) this.played.push({ ev, t0: t, beat: this.beat })
      if (ev.kind === 'hit' && ev.drum === 'kick') this.kicks.push(t)
    }
    this.marks.push({ step, time })
    if (this.marks.length > 128) this.marks.splice(0, 64)
    if (this.played.length > 48) this.played.splice(0, 24)
    if (this.kicks.length > 32) this.kicks.splice(0, 16)
    if (this.mix.gate) this.scheduleGate(step, time)
  }

  // GATE: chop the whole mix into pieces in time with the song, on for a little over half of each
  private scheduleGate(step: number, time: number) {
    const pieces = GATE_RATES[this.mix.gate]
    const g = this.master!.gate.gain
    const beat = this.beat
    const from = (step % 4) / 4
    for (let m = Math.ceil(from * pieces - 1e-6); m / pieces < from + 0.25 - 1e-6; m++) {
      const t = time + (m / pieces - from) * beat
      g.setTargetAtTime(1, t, 0.002)
      g.setTargetAtTime(0, t + (beat / pieces) * 0.55, 0.003)
    }
  }

  // --------------------------------------------------------------------- what the page reads

  /** Where the song is, in steps from its start (fractional), or -1 when stopped */
  position(): number {
    if (!this.playing || !this.ctx) return -1
    const now = this.ctx.currentTime
    let last: { step: number; time: number } | null = null
    for (const mark of this.marks) {
      if (mark.time <= now) last = mark
      else break
    }
    if (!last) return this.marks.length ? this.marks[0].step : this.cursor * STEPS_PER_BLOCK
    return last.step + Math.min(1, (now - last.time) / this.stepSeconds)
  }

  /** The block sounding now, or the cursor's when stopped */
  blockNow() {
    const position = this.position()
    if (position < 0) return this.cursor
    return Math.min(SONG.length - 1, Math.floor(position / STEPS_PER_BLOCK))
  }

  /** The block a jump is waiting to go to, if any */
  queuedBlock() {
    return this.queued
  }

  /** The parts sounding right now */
  litChannels(): Set<Channel> {
    const lit = new Set<Channel>()
    if (!this.ctx) return lit
    const now = this.ctx.currentTime
    this.lights = this.lights.filter((light) => light.off > now)
    for (const light of this.lights) if (light.on <= now) lit.add(light.channel)
    return lit
  }

  /** The bass voice's settings at this moment, worked out from the same notes it is playing */
  readout(): Readout {
    const now = this.ctx?.currentTime ?? 0
    let current: Played | null = null
    for (const p of this.played) {
      if (p.t0 <= now && now < p.t0 + p.ev.len * p.beat) current = p
    }

    let duck = 1
    for (const kick of this.kicks) {
      if (kick > now) break
      const since = now - kick
      duck = since < 0.05 ? DUCK_FLOOR : 1 - (1 - DUCK_FLOOR) * Math.exp(-(since - 0.05) / 0.075)
    }

    const idle: Readout = {
      voice: null,
      cutoff: 0,
      reso: 0,
      rate: 0,
      drive: 0,
      fm: 0,
      vowel: 2,
      note: 41,
      duck,
    }
    if (!current) return idle
    const { ev, t0, beat } = current
    const beats = (now - t0) / beat
    const fraction = Math.min(1, beats / ev.len)
    const note = pitchAt(ev, beats)

    if (ev.kind === 'wobble') {
      return {
        voice: 'wobble',
        cutoff: wobbleCutoff(ev, beats),
        reso: (ev.reso ?? 12) / 16,
        rate: wobbleRate(ev, beats),
        drive: ev.drive ?? 5,
        fm: 0,
        vowel: idle.vowel,
        note,
        duck,
      }
    }
    if (ev.kind === 'growl') {
      const vowel = vowelAt(ev.vowels, fraction)
      const lower = VOWEL_ORDER[Math.floor(vowel)]
      const upper = VOWEL_ORDER[Math.ceil(vowel)]
      const mixAt = vowel - Math.floor(vowel)
      const [from, to] = ev.fm ?? [1, 1]
      return {
        voice: 'growl',
        cutoff: FORMANTS[lower][1] + (FORMANTS[upper][1] - FORMANTS[lower][1]) * mixAt,
        reso: 0.55,
        rate: ev.stutter ?? 0,
        drive: ev.drive ?? 7,
        fm: from + (to - from) * fraction,
        vowel,
        note,
        duck,
      }
    }
    return {
      voice: 'screech',
      cutoff: 1500 * Math.pow(3600 / 1500, fraction),
      reso: 0.12,
      rate: 0,
      drive: 9,
      fm: 1.8,
      vowel: idle.vowel,
      note,
      duck,
    }
  }

  dispose() {
    this.token++
    this.waiting = false
    this.pressed = false
    this.halt()
    this.silence?.pause()
    this.silence = null
    this.ctx?.removeEventListener('statechange', this.stateChange)
    this.ctx?.close().catch(() => {})
    this.ctx = null
    this.master = null
  }
}

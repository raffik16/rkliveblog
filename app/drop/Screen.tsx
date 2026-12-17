'use client'

import { useEffect, useRef } from 'react'
import type { DropEngine, Readout } from './engine/engine'
import { FORMANTS, RATE_NAMES, VOWEL_ORDER } from './engine/events'
import {
  crushBits,
  djHighpass,
  djLowpass,
  GATE_NAMES,
  GATE_RATES,
  type Mix,
} from './engine/session'
import { SONG, STEPS_PER_BLOCK, TOTAL_STEPS } from './engine/song'
import { MIX_KNOBS, noteName, type MixKey } from './params'
import styles from './drop.module.css'

/** Everything the screen draws from. Drop.tsx keeps it up to date; the screen reads it each frame. */
export interface ScreenState {
  mix: Mix
  playing: boolean
  /** The song starts as soon as the browser allows sound, which may need a press first */
  waiting: boolean
  looping: boolean
  /** The control last moved and when (performance.now), so its page can be shown for a moment */
  focus: { key: MixKey; at: number } | null
}

// How long a knob's page stays up after it was last moved, and how long it takes to fade
const PAGE_HOLD = 1400
const PAGE_FADE = 350
const BOOT = 900
// A new section's name, large: how long it holds and how long it fades
const TITLE_HOLD = 700
const TITLE_FADE = 900
// With nothing sounding and nothing changing for this long, the screen stops redrawing
const IDLE_AFTER = 700
const SLOW_FRAME_MS = 9
const SLOW_FRAMES = 20
const DESIGN_WIDTH = 320
const STATUS_HEIGHT = 30
// The screen height, in design units, from which the song map is drawn along the bottom
const MAP_HEIGHT = 180
// The spectrum's range, which the bass voice's filter is drawn against
const LOW_HZ = 40
const HIGH_HZ = 14000

function arrange(width: number, height: number) {
  const pad = width < 250 ? 10 : 14
  // The song map along the bottom, where there is room for it
  const strip = height >= MAP_HEIGHT ? Math.min(84, Math.max(56, height * 0.27)) : 0
  const main = { top: STATUS_HEIGHT + 1, bottom: height - strip }
  const tall = main.bottom - main.top >= 150
  return {
    width,
    height,
    pad,
    main,
    tall,
    graph: {
      left: pad,
      right: width - pad,
      top: main.top + (tall ? 72 : 34),
      bottom: main.bottom - 8,
    },
    map: strip ? { top: main.bottom + 20, bottom: height - 10 } : null,
  }
}

// What a biquad filter lets through at one frequency, in dB: the "Audio EQ Cookbook" maths
// the browser's BiquadFilterNode runs, worked out by hand so a curve can be drawn for any
// setting without an audio node
function biquadDb(
  type: 'lowpass' | 'highpass',
  freq: number,
  cutoff: number,
  resonanceDb: number,
  sampleRate = 48000
) {
  const w0 = (2 * Math.PI * Math.min(cutoff, sampleRate * 0.49)) / sampleRate
  const alpha = Math.sin(w0) / (2 * Math.pow(10, resonanceDb / 20))
  const cos = Math.cos(w0)
  const b =
    type === 'lowpass'
      ? [(1 - cos) / 2, 1 - cos, (1 - cos) / 2]
      : [(1 + cos) / 2, -(1 + cos), (1 + cos) / 2]
  const a = [1 + alpha, -2 * cos, 1 - alpha]
  const w = (2 * Math.PI * freq) / sampleRate
  const mag = (c: number[]) => {
    const re = c[0] + c[1] * Math.cos(w) + c[2] * Math.cos(2 * w)
    const im = c[1] * Math.sin(w) + c[2] * Math.sin(2 * w)
    return Math.hypot(re, im)
  }
  return 20 * Math.log10(mag(b) / mag(a) + 1e-9)
}

/** A band-pass's gain at `freq`, 0..1 */
const band = (freq: number, centre: number, q: number) =>
  1 / Math.sqrt(1 + q * q * Math.pow(freq / centre - centre / freq, 2))

/** The bass voice's filter, in dB, at one frequency */
function voiceDb(r: Readout, freq: number) {
  if (r.voice === 'wobble') return biquadDb('lowpass', freq, r.cutoff, r.reso * 16)
  if (r.voice === 'screech') return 20 * Math.log10(band(freq, r.cutoff, 3) + 1e-6) + 6
  // The growl: three formants, between the two vowels it is gliding between
  const lower = FORMANTS[VOWEL_ORDER[Math.floor(r.vowel)]]
  const upper = FORMANTS[VOWEL_ORDER[Math.ceil(r.vowel)]]
  const f = r.vowel - Math.floor(r.vowel)
  const levels = [1, 0.75, 0.33]
  const qs = [6, 9, 10]
  let sum = 0
  for (let i = 0; i < 3; i++) {
    sum += levels[i] * band(freq, lower[i] + (upper[i] - lower[i]) * f, qs[i])
  }
  return 20 * Math.log10(sum + 1e-6) + 4
}

const clock = (seconds: number) => {
  const s = Math.max(0, Math.floor(seconds))
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}

interface Props {
  engine: DropEngine
  state: React.RefObject<ScreenState>
}

export default function Screen({ engine, state }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    const g = canvas?.getContext('2d')
    if (!canvas || !g) return

    const css = getComputedStyle(canvas)
    const mono = css.fontFamily
    const display = css.getPropertyValue('--screen-display').trim() || mono
    const lime = css.getPropertyValue('--ed-signal').trim() || '#d7ff3d'
    const cyan = css.getPropertyValue('--ed-cyan').trim() || '#3cc8ff'
    const pink = '#ff5c8a'
    const white = (alpha: number) => `rgba(255, 255, 255, ${alpha})`
    const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const touch = window.matchMedia('(hover: none)').matches

    let frame = 0
    let scale = 1
    let lay = arrange(DESIGN_WIDTH, 300)
    let samples: Float32Array<ArrayBuffer> | null = null
    let spectrum: Uint8Array<ArrayBuffer> | null = null
    let drawn: ScreenState | null = null
    let resized = true
    let lastBusy = performance.now()
    let slowFrames = 0
    let glow = true
    let shownBlock = -1
    let shownQueued: number | null = null
    let titleAt = -Infinity
    const started = performance.now()

    const resize = () => {
      const width = canvas.clientWidth
      const height = canvas.clientHeight
      if (!width || !height) return
      const dpr = Math.min(window.devicePixelRatio || 1, 2.5)
      canvas.width = Math.round(width * dpr)
      canvas.height = Math.round(height * dpr)
      // A wide, short screen (an upright tablet's) grows its text less, to keep room for the map
      const zoom = Math.min(
        1.6,
        Math.max(0.9, width / DESIGN_WIDTH),
        Math.max(1, height / MAP_HEIGHT)
      )
      scale = dpr * zoom
      lay = arrange(width / zoom, height / zoom)
      resized = true
    }
    const observer = new ResizeObserver(resize)
    observer.observe(canvas)
    resize()
    document.fonts?.ready.then(() => {
      resized = true
    })

    const text = (
      value: string,
      x: number,
      y: number,
      size: number,
      color: string,
      align: CanvasTextAlign = 'left',
      weight = 500,
      family = mono
    ) => {
      g.font = `${weight} ${size}px ${family}`
      g.textAlign = align
      g.fillStyle = color
      g.fillText(value, x, y)
      return g.measureText(value).width
    }

    const glowLine = (color: string, width: number, trace: () => void) => {
      g.lineJoin = 'round'
      g.lineCap = 'round'
      g.strokeStyle = color
      g.shadowColor = color
      g.shadowBlur = glow ? 10 * scale : 0
      g.lineWidth = width
      g.beginPath()
      trace()
      g.stroke()
      g.shadowBlur = 0
    }

    // ------------------------------------------------------------------ what is playing
    const drawScope = (
      analyser: AnalyserNode | null,
      data: Float32Array | null,
      st: ScreenState
    ) => {
      const { main, width, pad } = lay
      const mid = (main.top + main.bottom) / 2
      const half = (main.bottom - main.top) / 2 - 2

      g.strokeStyle = white(0.1)
      g.lineWidth = 1
      g.beginPath()
      g.moveTo(0, mid)
      g.lineTo(width, mid)
      g.stroke()

      if (!analyser || !data || !st.playing) {
        let first = touch ? 'TAP PLAY' : 'PRESS PLAY'
        if (st.waiting) first = touch ? 'TAP ANYWHERE TO PLAY' : 'CLICK OR PRESS A KEY TO PLAY'
        text(first, width / 2, mid - 8, 11, white(0.7), 'center', 600)
        if (half > 30) text('BEST ON HEADPHONES', width / 2, mid + 18, 8, white(0.55), 'center')
        if (!analyser || !data) return
      }

      // Spectrum, faint, behind the trace: bars from 40 Hz to 14 kHz on a log scale
      if (!spectrum || spectrum.length !== analyser.frequencyBinCount) {
        spectrum = new Uint8Array(analyser.frequencyBinCount)
      }
      analyser.getByteFrequencyData(spectrum)
      const hzPerBin = analyser.context.sampleRate / analyser.fftSize
      const bars = Math.round(width / 7.3)
      const alpha = g.globalAlpha
      g.globalAlpha = alpha * 0.24
      g.fillStyle = cyan
      for (let i = 0; i < bars; i++) {
        const freq = LOW_HZ * Math.pow(HIGH_HZ / LOW_HZ, i / (bars - 1))
        const level = spectrum[Math.min(spectrum.length - 1, Math.round(freq / hzPerBin))] / 255
        const height = level * level * half * 1.7
        g.fillRect((i / bars) * width + 1, main.bottom - height, width / bars - 2, height)
      }
      g.globalAlpha = alpha

      // The bass voice's filter, on the same frequency scale as the spectrum under it: the
      // wobble's low-pass swinging open and shut, the growl's vowels, the screech's band
      const r = engine.readout()
      if (r.voice && st.playing) {
        const yOf = (db: number) => main.bottom - 6 - ((Math.max(-30, db) + 30) / 50) * half * 1.6
        g.save()
        g.globalAlpha = alpha * 0.85
        glowLine(pink, 1.3, () => {
          for (let x = 0; x <= width; x += 3) {
            const freq = LOW_HZ * Math.pow(HIGH_HZ / LOW_HZ, x / width)
            const y = yOf(Math.min(20, voiceDb(r, freq)))
            if (x === 0) g.moveTo(x, y)
            else g.lineTo(x, y)
          }
        })
        g.restore()
        const rate = r.rate ? ` · ${RATE_NAMES[r.rate] ?? ''}` : ''
        const vowel =
          r.voice === 'growl' ? ` · ${VOWEL_ORDER[Math.round(r.vowel)].toUpperCase()}` : ''
        const label = `${r.voice.toUpperCase()} · ${noteName(Math.round(r.note))}${rate}${vowel}`
        text(label, pad, main.top + 16, 8.5, pink, 'left', 600)
      }

      if (!st.playing) return
      // Start each frame where the wave crosses zero going up, so the trace holds still
      const shown = data.length / 2
      let start = 0
      for (let i = 1; i < shown; i++) {
        if (data[i - 1] < 0 && data[i] >= 0) {
          start = i
          break
        }
      }
      glowLine(lime, 1.6, () => {
        for (let i = 0; i < shown; i++) {
          const x = (i / (shown - 1)) * width
          const y = mid - Math.max(-1, Math.min(1, data[start + i])) * half * 0.92
          if (i === 0) g.moveTo(x, y)
          else g.lineTo(x, y)
        }
      })
    }

    // A new section's name, large, over the scope
    const drawTitle = (block: number, now: number) => {
      const age = now - titleAt
      if (age > TITLE_HOLD + TITLE_FADE) return
      const { main, width } = lay
      const fade = age < TITLE_HOLD ? 1 : 1 - (age - TITLE_HOLD) / TITLE_FADE
      const size = Math.min(54, (main.bottom - main.top) * 0.42, width / 5.2)
      const name = SONG[block].name.toUpperCase()
      const y = (main.top + main.bottom) / 2 + size * 0.36
      const alpha = g.globalAlpha
      g.globalAlpha = alpha * fade
      g.fillStyle = 'rgba(5, 6, 10, 0.55)'
      g.fillRect(0, main.top, width, main.bottom - main.top)
      if (glow) {
        g.shadowColor = lime
        g.shadowBlur = 18 * scale
      }
      text(name, width / 2, y, size, white(0.97), 'center', 600, display)
      g.shadowBlur = 0
      g.globalAlpha = alpha
    }

    // ------------------------------------------------- the knob being turned, as a picture
    const drawFilterPage = (m: Mix) => {
      const { graph } = lay
      const width = graph.right - graph.left
      const height = graph.bottom - graph.top
      const yOf = (db: number) => graph.top + ((24 - db) / 60) * height
      g.strokeStyle = white(0.12)
      g.lineWidth = 1
      g.beginPath()
      g.moveTo(graph.left, yOf(0))
      g.lineTo(graph.right, yOf(0))
      g.stroke()
      const lp = djLowpass(m.filter)
      const hp = djHighpass(m.filter)
      const q = m.reso * 14
      glowLine(lime, 1.8, () => {
        for (let i = 0; i <= width; i += 2) {
          const freq = 20 * Math.pow(1000, i / width)
          let db = 0
          if (lp < 20000) db = biquadDb('lowpass', freq, lp, q)
          else if (hp > 20) db = biquadDb('highpass', freq, hp, q)
          const y = yOf(Math.max(-36, Math.min(24, db)))
          if (i === 0) g.moveTo(graph.left + i, y)
          else g.lineTo(graph.left + i, y)
        }
      })
    }

    // The beat, counted in the song while it plays, so a page's animation is in time with it
    const beatAt = (m: Mix, now: number) => {
      const position = engine.position()
      return position >= 0 ? position / 4 : ((now / 1000) * m.tempo) / 60
    }

    // Two beats of the gate: the pieces it lets through, lit as the song passes them
    const drawGatePage = (m: Mix, now: number) => {
      const { graph } = lay
      const pieces = GATE_RATES[Math.round(m.gate)]
      const width = graph.right - graph.left
      const top = graph.top + 4
      const height = Math.min(26, graph.bottom - top)
      if (!pieces) {
        g.fillStyle = white(0.85)
        g.fillRect(graph.left, top, width, height)
        return
      }
      const across = (beatAt(m, now) % 2) / 2
      const count = pieces * 2
      for (let i = 0; i < count; i++) {
        const x = graph.left + (i / count) * width
        const on = across >= i / count && across < (i + 0.55) / count
        g.fillStyle = on && !calm ? lime : white(0.8)
        g.fillRect(x, top, (width / count) * 0.55, height)
      }
    }

    // A sine wave rounded to as many levels as the crusher leaves
    const drawCrushPage = (m: Mix) => {
      const { graph } = lay
      const mid = (graph.top + graph.bottom) / 2
      const half = (graph.bottom - graph.top) / 2 - 3
      const width = graph.right - graph.left
      const bits = crushBits(m.crush)
      // A screen this size cannot show more than a few levels, so the picture is a cartoon
      const levels = bits ? Math.max(1, Math.pow(2, bits - 1) / 32) * 2 : 0
      glowLine(lime, 1.8, () => {
        for (let i = 0; i <= width; i++) {
          let v = Math.sin((i / width) * Math.PI * 4)
          if (levels) v = Math.round(v * levels) / levels
          const y = mid - v * half
          if (i === 0) g.moveTo(graph.left + i, y)
          else g.lineTo(graph.left + i, y)
        }
      })
    }

    const drawBarPage = (position: number, key: MixKey, m: Mix, now: number) => {
      const { graph, tall, main } = lay
      const y = (graph.top + graph.bottom) / 2
      const width = graph.right - graph.left
      g.fillStyle = white(0.12)
      g.fillRect(graph.left, y - 3, width, 6)
      g.fillStyle = white(0.92)
      g.fillRect(graph.left, y - 3, width * position, 6)
      if (key === 'tempo' && !calm) {
        const beat = beatAt(m, now)
        g.globalAlpha *= 1 - (beat - Math.floor(beat))
        g.fillStyle = lime
        g.beginPath()
        g.arc(graph.right - 6, tall ? main.top + 30 : y - 14, 4.5, 0, Math.PI * 2)
        g.fill()
      }
    }

    const heading = (name: string, value: string) => {
      const { main, pad, width, tall } = lay
      if (tall) {
        text(name, pad, main.top + 25, 9, white(0.62))
        text(value, pad, main.top + 57, 28, white(0.96), 'left', 600)
      } else {
        text(name, pad, main.top + 21, 9, white(0.62))
        text(value, width - pad, main.top + 23, 17, white(0.96), 'right', 600)
      }
    }

    const drawPage = (st: ScreenState, now: number) => {
      const key = st.focus!.key
      const def = MIX_KNOBS.find((k) => k.key === key)!
      const m = st.mix
      heading(def.name.toUpperCase(), def.format(m[key]))
      if (lay.graph.bottom - lay.graph.top < 16) return
      if (key === 'filter' || key === 'reso') drawFilterPage(m)
      else if (key === 'gate') drawGatePage(m, now)
      else if (key === 'crush') drawCrushPage(m)
      else drawBarPage((m[key] - def.min) / (def.max - def.min), key, m, now)
    }

    // ------------------------------------------------------------------------ the song map
    const drawMap = (area: { top: number; bottom: number }, position: number, st: ScreenState) => {
      const { pad, width } = lay
      const column = (width - pad * 2) / SONG.length
      const lane = area.bottom - area.top
      const block = engine.blockNow()
      const queued = engine.queuedBlock()

      for (let i = 0; i < SONG.length; i++) {
        const x = pad + i * column
        const height = Math.max(3, SONG[i].energy * (lane - 4))
        const here = i === block
        if (here && glow && st.playing) {
          g.shadowColor = lime
          g.shadowBlur = 8 * scale
        }
        g.fillStyle = here ? lime : SONG[i].energy >= 0.9 ? white(0.62) : white(0.34)
        g.fillRect(x + 1, area.bottom - height, column - 2, height)
        g.shadowBlur = 0
        if (i === queued) {
          g.strokeStyle = white(0.9)
          g.lineWidth = 1
          g.strokeRect(x + 0.5, area.top + 0.5, column - 1, lane - 1)
        }
      }

      // Looping: a bracket over the block going round
      if (st.looping) {
        const x = pad + block * column
        g.strokeStyle = cyan
        g.lineWidth = 1.5
        g.beginPath()
        g.moveTo(x + 1, area.top + 4)
        g.lineTo(x + 1, area.top)
        g.lineTo(x + column - 1, area.top)
        g.lineTo(x + column - 1, area.top + 4)
        g.stroke()
      }

      const steps = position >= 0 ? position : block * STEPS_PER_BLOCK
      if (position >= 0) {
        const x = pad + (steps / TOTAL_STEPS) * (width - pad * 2)
        g.fillStyle = white(0.95)
        g.fillRect(x - 0.75, area.top - 2, 1.5, lane + 2)
      }

      const stepSeconds = 15 / st.mix.tempo
      const name = SONG[block].name.toUpperCase()
      const label = queued !== null ? `${name} → ${SONG[queued].name.toUpperCase()}` : name
      text(label, pad, area.top - 7, 8, white(0.62))
      const time = `${clock(steps * stepSeconds)} / ${clock(TOTAL_STEPS * stepSeconds)}`
      text(time, width - pad, area.top - 7, 8, white(0.62), 'right')
    }

    const drawStatus = (st: ScreenState, block: number) => {
      const { pad, width } = lay
      const y = 21
      const tempo = `${Math.round(st.mix.tempo)} BPM`
      const title = `${SONG[block].name.toUpperCase()}  ${block + 1}/${SONG.length}`
      const left = pad + text(title, pad, y, 9, white(0.9)) + 12
      const right = width - pad - text(tempo, width - pad, y, 9, white(0.62), 'right') - 10

      const flags: [long: string, short: string, color: string][] = []
      if (st.playing) flags.push(['▶ PLAY', '▶', lime])
      if (st.looping) flags.push(['⟲ LOOP', '⟲', cyan])
      if (st.mix.gate) {
        const gate = GATE_NAMES[Math.round(st.mix.gate)]
        flags.push([`GATE ${gate}`, gate, pink])
      }
      g.font = `500 9px ${mono}`
      const widthOf = (which: 0 | 1) =>
        flags.reduce((sum, flag) => sum + g.measureText(flag[which]).width + 10, 0)
      const which = left + widthOf(0) <= right ? 0 : 1
      if (left + widthOf(which) > right) return
      let x = left
      for (const flag of flags) x += text(flag[which], x, y, 9, flag[2]) + 10
    }

    // --------------------------------------------------------------------------- one frame
    const draw = () => {
      frame = requestAnimationFrame(draw)
      const st = state.current
      const now = performance.now()

      const analyser = engine.analyser
      let sounding = false
      if (analyser) {
        if (!samples || samples.length !== analyser.fftSize) {
          samples = new Float32Array(analyser.fftSize)
        }
        analyser.getFloatTimeDomainData(samples)
        for (let i = 0; i < samples.length; i += 8) {
          if (Math.abs(samples[i]) > 0.0015) {
            sounding = true
            break
          }
        }
      }

      const block = engine.blockNow()
      if (block !== shownBlock) {
        // A section's name comes up as the song arrives in it, not on every block
        const arrived = shownBlock >= 0 && SONG[shownBlock].name !== SONG[block].name
        if (st.playing && arrived && !calm) titleAt = now
        shownBlock = block
        resized = true
      }
      const queued = engine.queuedBlock()
      if (queued !== shownQueued) {
        shownQueued = queued
        resized = true
      }

      const age = st.focus ? now - st.focus.at : Infinity
      const paging = age < PAGE_HOLD + PAGE_FADE
      const booting = now - started < BOOT
      const titling = now - titleAt < TITLE_HOLD + TITLE_FADE
      if (sounding || st.playing || paging || booting || titling || resized || st !== drawn) {
        lastBusy = now
      }
      if (now - lastBusy > IDLE_AFTER) return
      drawn = st
      resized = false

      const { width, height, main } = lay
      g.setTransform(scale, 0, 0, scale, 0, 0)
      g.globalAlpha = 1
      g.fillStyle = '#05060a'
      g.fillRect(0, 0, width, height)
      g.textBaseline = 'alphabetic'

      const boot = calm ? 1 : Math.min(1, (now - started) / BOOT)
      if (boot < 1) {
        const open = 1 - Math.pow(1 - boot, 3)
        g.save()
        g.beginPath()
        g.rect(0, (height / 2) * (1 - open), width, height * open)
        g.clip()
      }

      drawStatus(st, block)
      g.fillStyle = white(0.12)
      g.fillRect(0, STATUS_HEIGHT, width, 1)
      if (lay.map) g.fillRect(0, main.bottom, width, 1)

      const page = age < PAGE_HOLD ? 1 : Math.max(0, 1 - (age - PAGE_HOLD) / PAGE_FADE)
      g.save()
      g.beginPath()
      g.rect(0, main.top, width, main.bottom - main.top)
      g.clip()
      if (page < 1) {
        g.globalAlpha = 1 - page
        drawScope(analyser, samples, st)
        if (titling) drawTitle(block, now)
      }
      if (page > 0) {
        g.globalAlpha = page
        drawPage(st, now)
      }
      g.restore()
      g.globalAlpha = 1

      if (lay.map) drawMap(lay.map, engine.position(), st)
      if (boot < 1) g.restore()

      if (glow) {
        slowFrames = performance.now() - now > SLOW_FRAME_MS ? slowFrames + 1 : 0
        if (slowFrames >= SLOW_FRAMES) glow = false
      }
    }
    draw()

    return () => {
      cancelAnimationFrame(frame)
      observer.disconnect()
    }
  }, [engine, state])

  return (
    <canvas
      ref={canvasRef}
      className={styles.screen}
      role="img"
      aria-label="Display: the sound as it plays, the shape of the bass voice's filter, the knob being turned, and a map of the song"
    />
  )
}

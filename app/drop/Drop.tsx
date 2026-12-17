'use client'

import { memo, useCallback, useEffect, useRef, useState } from 'react'
import Link from 'next/link'
import { cx } from '@/lib/edition/cx'
import { DropEngine } from './engine/engine'
import { PARTS, type Part } from './engine/events'
import { INITIAL_MIX, type Mix } from './engine/session'
import { SECTIONS, SONG } from './engine/song'
import { Gauge, Knob, KNOB_SWEEP, ringStyle } from './Knob'
import { GAUGES, LISTEN, MIX_KNOBS, PART_LABELS, fromPosition, type MixDef } from './params'
import Screen, { type ScreenState } from './Screen'
import styles from './drop.module.css'

export const POST_HREF = '/blog/bite-size-dubstep-web-audio'

// The Pocket Synth's colourways (app/synth/synth.module.css), remembered separately
const COLOURS = ['raspberry', 'ember', 'violet', 'cobalt', 'forest', 'ink'] as const
type Colour = (typeof COLOURS)[number]
const COLOUR_KEY = 'drop-colour'

// On a phone the controls don't all fit with the screen and the pads, so they are split into
// pages and one is shown at a time. Wider screens show everything and never see the tabs.
const TABS = [
  { id: 'song', label: 'Song' },
  { id: 'bass', label: 'Bass' },
  { id: 'mix', label: 'Mix' },
] as const
type Tab = (typeof TABS)[number]['id']

const NO_PARTS: ReadonlySet<Part> = new Set()
// How far a resting dial eases back each frame once the bass voice stops
const REST = 0.14

/** Which section a block is in, as an index into SECTIONS */
const sectionOf = (block: number) => {
  let index = 0
  SECTIONS.forEach((section, i) => {
    if (section.block <= block) index = i
  })
  return index
}

interface BlocksProps {
  onJump: (block: number) => void
}

// The song, sixteen blocks of four bars, where the Pocket Synth has its sixteen steps. The
// lights loop marks the one playing (data-now) and one waiting to be jumped to (data-queued).
const Blocks = memo(function Blocks({ onJump }: BlocksProps) {
  return (
    <div className={styles.steps} data-page="song" role="group" aria-label="Song: jump to a block">
      {SONG.map((block, i) => (
        <button
          key={i}
          type="button"
          className={styles.step}
          data-block={i}
          data-energy={block.energy >= 0.9 || undefined}
          data-start={(i > 0 && SONG[i - 1].name !== block.name) || undefined}
          aria-label={`Block ${i + 1}: ${block.name}`}
          style={{ '--i': i } as React.CSSProperties}
          onClick={() => onJump(i)}
        >
          <span className={styles.stepLed} />
          <span className={styles.stepNote}>{block.name}</span>
        </button>
      ))}
    </div>
  )
})

interface PartsProps {
  muted: ReadonlySet<Part>
  onToggle: (part: Part) => void
}

// One pad for each part of the song. It lights when that part plays; pressing it mutes it.
const Parts = memo(function Parts({ muted, onToggle }: PartsProps) {
  return (
    <div className={cx(styles.well, styles.pads)} role="group" aria-label="Parts: press to mute">
      {PARTS.map((part, i) => (
        <button
          key={part}
          type="button"
          className={styles.pad}
          data-part={part}
          data-muted={muted.has(part) || undefined}
          aria-pressed={!muted.has(part)}
          style={{ '--i': i } as React.CSSProperties}
          onClick={() => onToggle(part)}
        >
          <span className={styles.padLight} />
          <span className={styles.padLabel}>{PART_LABELS[part]}</span>
          <span className={cx(styles.padKey, styles.hotkey)}>{i + 1}</span>
        </button>
      ))}
    </div>
  )
})

export default function Drop() {
  const [mix, setMix] = useState<Mix>(INITIAL_MIX)
  const [playing, setPlaying] = useState(false)
  const [waiting, setWaiting] = useState(false)
  const [looping, setLooping] = useState(false)
  const [muted, setMuted] = useState<ReadonlySet<Part>>(NO_PARTS)
  const [colour, setColour] = useState<Colour>('raspberry')
  const [tab, setTab] = useState<Tab>('song')

  const engineRef = useRef<DropEngine | null>(null)
  if (!engineRef.current) engineRef.current = new DropEngine(INITIAL_MIX)
  const engine = engineRef.current

  const stageRef = useRef<HTMLDivElement>(null)
  const deviceRef = useRef<HTMLDivElement>(null)
  const focus = useRef<ScreenState['focus']>(null)

  const live = useRef({ playing, looping, muted })
  live.current = { playing, looping, muted }
  const renders = useRef(0)
  renders.current++

  const screenState = useRef<ScreenState>(null!)
  screenState.current = { mix, playing, waiting, looping, focus: focus.current }

  useEffect(() => engine.setMix(mix), [engine, mix])
  useEffect(() => engine.setLoop(looping), [engine, looping])

  useEffect(() => {
    engine.onChange = () => {
      setPlaying(engine.isPlaying)
      setWaiting(engine.isWaiting)
    }
    // The song starts by itself: now, if the browser already allows sound, or at the first
    // click, tap or key press (below). The drums are drawn a moment after the page is up.
    engine.autoplay()
    const id = window.setTimeout(() => engine.prepare().catch(() => {}), 250)
    return () => {
      window.clearTimeout(id)
      engine.onChange = null
      engine.dispose()
    }
  }, [engine])

  const arrived = useRef(false)
  useEffect(() => {
    if (arrived.current) return
    arrived.current = true
    try {
      const saved = localStorage.getItem(COLOUR_KEY) as Colour | null
      if (saved && COLOURS.includes(saved)) setColour(saved)
    } catch {
      // Storage is blocked: the default colour is fine
    }
  }, [])

  const pickColour = (next: Colour) => {
    setColour(next)
    try {
      localStorage.setItem(COLOUR_KEY, next)
    } catch {
      // Not remembered, still applied
    }
  }

  // Lights and dials. Everything is scheduled a moment before it sounds, so React state would
  // be early: each frame asks the engine what is sounding on the audio clock right now and
  // sets the lights, and turns the BASS dials, on the elements directly.
  useEffect(() => {
    let frame = 0
    let last = ''
    let seen = -1
    let dials: { cap: HTMLElement; ring: SVGPathElement }[] = []
    // Where each dial is pointing, 0..1
    const at = GAUGES.map(() => 0)
    let bass: HTMLElement | null = null
    const loop = () => {
      frame = requestAnimationFrame(loop)
      const device = deviceRef.current
      if (!device) return

      if (seen !== renders.current) {
        seen = renders.current
        bass = device.querySelector<HTMLElement>('[data-gauges]')
        dials = GAUGES.map((def) => {
          const el = device.querySelector<HTMLElement>(`[data-gauge="${def.key}"]`)!
          return {
            cap: el.querySelector<HTMLElement>('[data-cap]')!,
            ring: el.querySelector<SVGPathElement>('[data-ring]')!,
          }
        })
        last = ''
      }

      // The dials: exactly where the voice is while it plays, easing back to rest after
      const reading = engine.readout()
      const sounding = engine.isPlaying && reading.voice !== null
      GAUGES.forEach((def, i) => {
        const target = sounding || def.key === 'duck' ? def.position(reading) : 0
        let next = sounding ? target : at[i] + (target - at[i]) * REST
        if (Math.abs(next - target) < 0.002) next = target
        if (next === at[i]) return
        at[i] = next
        dials[i].cap.style.transform = `rotate(${(next - 0.5) * KNOB_SWEEP}deg)`
        Object.assign(dials[i].ring.style, ringStyle(next))
      })
      bass?.toggleAttribute('data-live', sounding)
      if (bass && sounding) bass.dataset.voice = reading.voice!

      const lit = engine.litChannels()
      const block = engine.blockNow()
      const queued = engine.queuedBlock()
      const position = engine.position()
      const beat = position >= 0 && Math.floor(position) % 4 === 0
      const now = `${renders.current}|${block}|${queued}|${beat}|${[...lit].sort().join()}`
      if (now === last) return
      last = now

      device
        .querySelectorAll<HTMLElement>('[data-part]')
        .forEach((pad) => pad.toggleAttribute('data-lit', lit.has(pad.dataset.part as Part)))
      device.querySelectorAll<HTMLElement>('[data-block]').forEach((el) => {
        const i = Number(el.dataset.block)
        el.toggleAttribute('data-now', i === block)
        el.toggleAttribute('data-queued', i === queued)
      })
      device.querySelector('[data-b="play"]')?.toggleAttribute('data-beat', beat)
    }
    loop()
    return () => cancelAnimationFrame(frame)
  }, [engine])

  // Put a knob's page on the screen. The screen reads screenState each frame, and a new
  // object is how it knows something changed.
  const show = (key: NonNullable<ScreenState['focus']>['key']) => {
    focus.current = { key, at: performance.now() }
    screenState.current = { ...screenState.current, focus: focus.current }
  }

  // ---------------------------------------------------------------------------- transport
  const togglePlay = useCallback(() => {
    if (engine.isPlaying) engine.stop()
    else engine.play()
  }, [engine])

  const jump = useCallback(
    (block: number) => {
      engine.jump(block)
      // Stopped, the jump is immediate: draw it now rather than on the next frame
      if (!engine.isPlaying) screenState.current = { ...screenState.current }
    },
    [engine]
  )

  const step = useCallback(
    (by: number) => {
      const from = engine.queuedBlock() ?? engine.blockNow()
      const index = Math.max(0, Math.min(SECTIONS.length - 1, sectionOf(from) + by))
      jump(SECTIONS[index].block)
    },
    [engine, jump]
  )

  const toggleLoop = useCallback(() => setLooping((on) => !on), [])

  // ------------------------------------------------------------------------------ the parts
  const setParts = useCallback(
    (next: ReadonlySet<Part>) => {
      PARTS.forEach((part) => engine.setMute(part, next.has(part)))
      live.current.muted = next
      setMuted(next)
    },
    [engine]
  )

  const togglePart = useCallback(
    (part: Part) => {
      const next = new Set(live.current.muted)
      if (next.has(part)) next.delete(part)
      else next.add(part)
      setParts(next)
    },
    [setParts]
  )

  const listen = (parts: Part[]) => setParts(new Set(PARTS.filter((p) => !parts.includes(p))))
  const listening = LISTEN.find(({ parts }) =>
    PARTS.every((part) => parts.includes(part) !== muted.has(part))
  )?.id

  // --------------------------------------------------------------------------------- knobs
  const turn = useCallback((def: MixDef, position: number) => {
    show(def.key)
    const value = fromPosition(def, position)
    setMix((m) => (m[def.key] === value ? m : { ...m, [def.key]: value }))
  }, [])

  const reset = useCallback((def: MixDef) => {
    show(def.key)
    setMix((m) => ({ ...m, [def.key]: INITIAL_MIX[def.key] }))
  }, [])

  // Every click, tap and key press anywhere on the page lets it make sound (engine.unlock), on
  // the way in, before anything else sees it. A song waiting for one (engine.autoplay) starts
  // on the way out, once the press has done its own job: a tap on a block starts the song
  // there, and a tap on PLAY starts it once rather than twice.
  //
  // Also the same touch handling as the Pocket Synth (Synth.tsx): buttons never take focus from
  // a click, so Space stays PLAY, and a finger that shares the glass with another still presses
  // what it lifts off.
  useEffect(() => {
    const stage = stageRef.current
    if (!stage) return
    const unlock = () => engine.unlock()
    // Not pointerdown: a finger touching the glass doesn't count as a press until it lifts
    const events = ['pointerup', 'touchend', 'mousedown', 'click', 'keydown'] as const
    events.forEach((name) =>
      document.addEventListener(name, unlock, { capture: true, passive: true })
    )
    const start = (e: MouseEvent) => {
      // A link leaves the page
      if (!engine.isWaiting || (e.target instanceof Element && e.target.closest('a'))) return
      engine.play()
    }
    window.addEventListener('click', start)

    const keepFocus = (e: MouseEvent) => {
      if (e.target instanceof Element && e.target.closest('button')) e.preventDefault()
    }
    stage.addEventListener('mousedown', keepFocus)

    const touches = new Map<number, { button: HTMLButtonElement | null; shared: boolean }>()
    let made: { button: HTMLButtonElement; pointerId: number; at: number } | null = null
    const touchDown = (e: PointerEvent) => {
      if (e.pointerType !== 'touch') return
      const shared = touches.size > 0
      if (shared) touches.forEach((touch) => (touch.shared = true))
      const button = e.target instanceof Element ? e.target.closest('button') : null
      touches.set(e.pointerId, { button: button && stage.contains(button) ? button : null, shared })
    }
    const touchUp = (e: PointerEvent) => {
      const touch = touches.get(e.pointerId)
      if (!touch) return
      touches.delete(e.pointerId)
      const { button, shared } = touch
      if (e.type !== 'pointerup' || !shared || !button || button.disabled) return
      const box = button.getBoundingClientRect()
      const { clientX: x, clientY: y } = e
      if (x < box.left || x > box.right || y < box.top || y > box.bottom) return
      made = { button, pointerId: e.pointerId, at: e.timeStamp }
      button.click()
    }
    const pressOnce = (e: MouseEvent) => {
      const last = made
      if (!last || !e.isTrusted || e.timeStamp - last.at > 700) return
      if (!(e.target instanceof Node) || !last.button.contains(e.target)) return
      const finger = (e as Partial<PointerEvent>).pointerId
      if (finger !== undefined && finger !== last.pointerId) return
      made = null
      e.preventDefault()
      e.stopPropagation()
    }
    const forget = () => touches.clear()
    window.addEventListener('pointerdown', touchDown, true)
    window.addEventListener('pointerup', touchUp, true)
    window.addEventListener('pointercancel', touchUp, true)
    window.addEventListener('blur', forget)
    stage.addEventListener('click', pressOnce, true)

    return () => {
      events.forEach((name) => document.removeEventListener(name, unlock, { capture: true }))
      window.removeEventListener('click', start)
      stage.removeEventListener('mousedown', keepFocus)
      window.removeEventListener('pointerdown', touchDown, true)
      window.removeEventListener('pointerup', touchUp, true)
      window.removeEventListener('pointercancel', touchUp, true)
      window.removeEventListener('blur', forget)
      stage.removeEventListener('click', pressOnce, true)
    }
  }, [engine])

  // Computer keyboard, and leaving the page
  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (e.repeat || e.metaKey || e.ctrlKey || e.altKey) return
      const target = e.target instanceof Element ? e.target : null
      if (target?.closest('input, textarea, select, [contenteditable], [role="slider"]')) return

      if (e.code === 'Space') {
        if (target?.closest('button, a')) return
        e.preventDefault()
        return togglePlay()
      }
      if (e.code === 'ArrowLeft' || e.code === 'ArrowRight') {
        e.preventDefault()
        step(e.code === 'ArrowLeft' ? -1 : 1)
      } else if (e.code === 'KeyL') {
        toggleLoop()
      } else {
        const digit = /^Digit([1-8])$/.exec(e.code)
        if (digit) togglePart(PARTS[Number(digit[1]) - 1])
      }
      // A song waiting for a key press starts after the key has done its own job, so an arrow
      // starts it at a section and a number with that part muted. Not Escape or Tab, which are
      // for getting away and which a browser doesn't count as a press, and not Enter on a
      // button, which clicks it: the click starts the song (above).
      const press = e.key.length === 1 || e.key.startsWith('Arrow') || e.key === 'Enter'
      const clicks = e.key === 'Enter' && target?.closest('button, a')
      if (engine.isWaiting && press && !clicks) engine.play()
    }

    // Unlike the Pocket Synth, a song keeps playing in a background tab (the engine looks
    // further ahead while hidden). Stopped, the audio clock rests.
    const visibility = () => {
      if (document.hidden) engine.sleep()
      else engine.wake()
    }

    window.addEventListener('keydown', down)
    document.addEventListener('visibilitychange', visibility)
    return () => {
      window.removeEventListener('keydown', down)
      document.removeEventListener('visibilitychange', visibility)
    }
  }, [engine, step, toggleLoop, togglePart, togglePlay])

  const nextColour = COLOURS[(COLOURS.indexOf(colour) + 1) % COLOURS.length]

  return (
    <div className={styles.stage} ref={stageRef}>
      <header className={styles.head}>
        <h1 className={styles.title}>
          Bite <em>Size</em>
        </h1>
        <p className={styles.hint}>
          <span className={styles.desk}>
            <kbd>Space</kbd> play · <kbd>1</kbd>–<kbd>8</kbd> mute · <kbd>←</kbd> <kbd>→</kbd>{' '}
            section · <kbd>L</kbd> loop ·{' '}
          </span>
          Tap a block to jump to it · Turn the mix knobs while it plays
        </p>
        <div className={styles.headSide}>
          <div className={styles.colours} role="group" aria-label="Body colour">
            {COLOURS.map((name) => (
              <button
                key={name}
                type="button"
                className={styles.colour}
                data-colour={name}
                aria-label={name}
                aria-pressed={colour === name}
                onClick={() => pickColour(name)}
              />
            ))}
          </div>
          <button
            type="button"
            className={cx(styles.colour, styles.cycle)}
            data-colour={colour}
            aria-label={`Body colour: ${colour}. Change to ${nextColour}`}
            onClick={() => pickColour(nextColour)}
          />
          <Link href={POST_HREF} className="ed-pill ed-pill--outline">
            How it was made
            <span className="ed-pill__arrow" aria-hidden="true">
              →
            </span>
          </Link>
        </div>
      </header>

      <div className={styles.fit}>
        <div
          className={styles.device}
          data-colour={colour}
          data-tab={tab}
          data-waiting={(waiting && !playing) || undefined}
          ref={deviceRef}
        >
          <div className={styles.bezel}>
            <Screen engine={engine} state={screenState} />
          </div>

          {/* What the bass is doing, turned by the song: a picture, so hidden from assistive
              technology, which hears the music itself */}
          <section
            className={cx(styles.knobs, styles.knobsLeft)}
            data-page="bass"
            data-gauges
            aria-hidden="true"
          >
            <span className={styles.legend}>Bass voice · live</span>
            {GAUGES.map((def) => (
              <Gauge key={def.key} def={def} />
            ))}
          </section>

          <section className={cx(styles.knobs, styles.knobsRight)} data-page="mix" aria-label="Mix">
            <span className={styles.legend} aria-hidden="true">
              Master mix
            </span>
            {MIX_KNOBS.map((def) => (
              <Knob key={def.key} def={def} value={mix[def.key]} onTurn={turn} onReset={reset} />
            ))}
          </section>

          <div className={cx(styles.well, styles.transport)} role="group" aria-label="Transport">
            <button
              type="button"
              className={styles.button}
              data-b="play"
              data-tone="play"
              aria-pressed={playing}
              onClick={togglePlay}
            >
              {playing ? 'Stop' : 'Play'}
            </button>
            <button
              type="button"
              className={styles.button}
              data-b="loop"
              data-page="song"
              aria-pressed={looping}
              aria-label="Loop the block playing"
              onClick={toggleLoop}
            >
              Loop
            </button>
            <button
              type="button"
              className={styles.button}
              data-b="prev"
              data-page="song"
              aria-label="Previous section"
              onClick={() => step(-1)}
            >
              ◀◀
            </button>
            <button
              type="button"
              className={styles.button}
              data-b="next"
              data-page="song"
              aria-label="Next section"
              onClick={() => step(1)}
            >
              ▶▶
            </button>
          </div>

          <div
            className={cx(styles.well, styles.listen)}
            data-page="song"
            role="group"
            aria-label="Listen to"
          >
            {LISTEN.map(({ id, label, parts }) => (
              <button
                key={id}
                type="button"
                className={styles.button}
                aria-pressed={listening === id}
                aria-label={`Listen to ${id === 'all' ? 'everything' : `the ${label.toLowerCase()} only`}`}
                onClick={() => listen(parts)}
              >
                {label}
              </button>
            ))}
          </div>

          <div className={styles.tabs} role="group" aria-label="Controls shown">
            {TABS.map(({ id, label }) => (
              <button
                key={id}
                type="button"
                className={styles.tab}
                data-t={id}
                aria-pressed={tab === id}
                onClick={() => setTab(id)}
              >
                {label}
              </button>
            ))}
          </div>

          <Blocks onJump={jump} />
          <Parts muted={muted} onToggle={togglePart} />
        </div>
      </div>
    </div>
  )
}

'use client'

import { memo, useRef, useState } from 'react'
import { cx } from '@/lib/edition/cx'
import { toPosition, type GaugeDef, type MixDef } from './params'
import styles from './drop.module.css'

// The dial sweeps 270 degrees, from 7 o'clock round to 5 o'clock
const SWEEP = 270
// Pixels of vertical drag for the full sweep
const TRAVEL = 180
// Two presses closer together than this reset the knob
const DOUBLE_PRESS_MS = 320
const ARC = 'M16.4 47.6 A22 22 0 1 1 47.6 47.6'
const clamp = (n: number) => Math.min(1, Math.max(0, n))

/** The lit part of the ring: from the start, or from the top for a knob with a middle */
export function ringStyle(position: number, bipolar = false): React.CSSProperties {
  if (!bipolar) return { strokeDasharray: 100, strokeDashoffset: 100 - position * 100 }
  const from = Math.min(50, position * 100)
  return { strokeDasharray: `${Math.abs(position * 100 - 50)} 200`, strokeDashoffset: -from }
}

interface KnobProps {
  def: MixDef
  value: number
  /** Called with the knob's new position, 0..1 */
  onTurn: (def: MixDef, position: number) => void
  /** Two quick presses: put it back to where it started */
  onReset: (def: MixDef) => void
}

// The same knob as the Pocket Synth's (app/synth/Knob.tsx): drag up and down to turn it, hold
// Shift for fine steps, press it twice quickly to reset it, or tab to it and use the arrow
// keys. To assistive technology it is a slider.
export const Knob = memo(function Knob({ def, value, onTurn, onReset }: KnobProps) {
  const position = Math.round(toPosition(def, value) * 1e4) / 1e4
  const display = def.format(value)
  const [dragging, setDragging] = useState(false)
  const drag = useRef<{ y: number; position: number } | null>(null)
  const lastPress = useRef(-Infinity)
  // A stepped knob moves a whole step for each arrow press
  const unit = def.step ? def.step / (def.max - def.min) : 0

  const onPointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    if (e.pointerType === 'mouse' && e.button !== 0) return
    e.currentTarget.setPointerCapture(e.pointerId)
    // Turning a knob does not take keyboard focus: Space belongs to PLAY
    e.preventDefault()
    if (e.timeStamp - lastPress.current < DOUBLE_PRESS_MS) {
      lastPress.current = -Infinity
      onReset(def)
      return
    }
    lastPress.current = e.timeStamp
    drag.current = { y: e.clientY, position }
    setDragging(true)
  }
  const onPointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!drag.current) return
    const pixels = drag.current.y - e.clientY
    if (Math.abs(pixels) > 3) lastPress.current = -Infinity
    onTurn(def, clamp(drag.current.position + (pixels / TRAVEL) * (e.shiftKey ? 0.2 : 1)))
  }
  const onPointerEnd = () => {
    drag.current = null
    setDragging(false)
  }

  const onKeyDown = (e: React.KeyboardEvent) => {
    const small = unit || (e.shiftKey ? 0.005 : 0.02)
    const moves: Record<string, number> = {
      ArrowUp: position + small,
      ArrowRight: position + small,
      ArrowDown: position - small,
      ArrowLeft: position - small,
      PageUp: position + Math.max(unit, 0.1),
      PageDown: position - Math.max(unit, 0.1),
      Home: 0,
      End: 1,
    }
    if (!(e.key in moves)) return
    e.preventDefault()
    // Keep the arrow keys from also moving through the song
    e.stopPropagation()
    onTurn(def, clamp(moves[e.key]))
  }

  return (
    <div className={styles.knob}>
      <div
        className={styles.dial}
        role="slider"
        tabIndex={0}
        aria-label={def.name}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(position * 100)}
        aria-valuetext={display}
        data-dragging={dragging || undefined}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerEnd}
        onPointerCancel={onPointerEnd}
        onLostPointerCapture={onPointerEnd}
        onKeyDown={onKeyDown}
        style={{ '--turn': `${(position - 0.5) * SWEEP}deg` } as React.CSSProperties}
      >
        <svg viewBox="0 0 64 64" aria-hidden="true">
          <path className={styles.ringTrack} d={ARC} pathLength={100} />
          {def.bipolar && <path className={styles.ringMid} d="M32 3.6 V6.6" />}
          <path
            className={styles.ringValue}
            d={ARC}
            pathLength={100}
            style={ringStyle(position, def.bipolar)}
          />
        </svg>
        <span className={styles.cap} aria-hidden="true" />
      </div>
      <span className={styles.knobLabel} aria-hidden="true">
        {def.label}
      </span>
    </div>
  )
})

// A dial nobody turns: the bass voice turns it, sixty times a second. Drop.tsx moves the cap
// and the ring directly, so React never redraws it.
export const Gauge = memo(function Gauge({ def }: { def: GaugeDef }) {
  return (
    <div className={styles.knob} data-gauge={def.key}>
      <div className={cx(styles.dial, styles.gauge)}>
        <svg viewBox="0 0 64 64">
          <path className={styles.ringTrack} d={ARC} pathLength={100} />
          <path
            className={styles.ringValue}
            d={ARC}
            pathLength={100}
            style={ringStyle(0)}
            data-ring
          />
        </svg>
        <span className={styles.cap} data-cap />
      </div>
      <span className={styles.knobLabel}>{def.label}</span>
    </div>
  )
})

export const KNOB_SWEEP = SWEEP

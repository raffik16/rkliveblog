import { roomImpulse } from '../../../../app/synth/engine'
import { renderKit } from '../../../../app/drop/engine/kit'
import { buildMaster, createSession, schedule, INITIAL_MIX, TEMPO } from '../../../../app/drop/engine/session'
import { SONG, STEP_EVENTS, STEPS_PER_BLOCK } from '../../../../app/drop/engine/song'
import type { Part } from '../../../../app/drop/engine/events'

async function renderSong(from = 0, to = SONG.length, muted: Part[] = [], sr = 44100, tempo = TEMPO, raw = false) {
  const beat = 60 / tempo
  const step = beat / 4
  const t0 = performance.now()
  const kit = await renderKit(sr, 60 / TEMPO)
  const seconds = (to - from) * STEPS_PER_BLOCK * step + 5
  const ctx = new OfflineAudioContext(2, Math.ceil(seconds * sr), sr)
  const room = roomImpulse(ctx, 2.4)
  const master = buildMaster(ctx, room, { ...INITIAL_MIX, tempo })
  const session = createSession(ctx, raw ? ctx.destination : master.input, kit, room, tempo, new Set(muted))
  const start = 0.05
  // Just in time, like the live engine: every 0.25 s of audio, schedule the next 0.4 s
  let next = from * STEPS_PER_BLOCK
  const last = to * STEPS_PER_BLOCK
  const fill = (until: number) => {
    while (next < last && start + (next - from * STEPS_PER_BLOCK) * step < until) {
      const block = Math.floor(next / STEPS_PER_BLOCK)
      const local = next % STEPS_PER_BLOCK
      const time = start + (next - from * STEPS_PER_BLOCK) * step
      for (const ev of STEP_EVENTS[block][local]) schedule(session, ev, time + (ev.at * 4 - local) * step)
      next++
    }
  }
  fill(0.4)
  const QUANTUM = 128 / sr
  for (let w = 0.25; w < seconds - 0.5; w += 0.25) {
    const at = Math.round(w / QUANTUM) * QUANTUM
    ctx.suspend(at).then(() => { fill(at + 0.4); ctx.resume() })
  }
  const scheduled = performance.now() - t0
  const buffer = await ctx.startRendering()
  return { buffer, scheduled, total: performance.now() - t0, step, start }
}

function stats(buffer: AudioBuffer, from: number, step: number, start: number) {
  const sr = buffer.sampleRate
  const L = buffer.getChannelData(0), R = buffer.getChannelData(1)
  let nan = 0
  const blocks: any[] = []
  const blockLen = STEPS_PER_BLOCK * step
  const count = Math.ceil((buffer.duration - start) / blockLen)
  for (let b = 0; b < count; b++) {
    const i0 = Math.floor((start + b * blockLen) * sr), i1 = Math.min(L.length, Math.floor((start + (b + 1) * blockLen) * sr))
    let peak = 0, sum = 0, clip = 0
    for (let i = i0; i < i1; i++) {
      const l = L[i], r = R[i]
      if (Number.isNaN(l) || Number.isNaN(r)) { nan++; continue }
      const a = Math.max(Math.abs(l), Math.abs(r))
      if (a > peak) peak = a
      if (a > 0.98) clip++
      sum += (l * l + r * r) / 2
    }
    const rms = Math.sqrt(sum / Math.max(1, i1 - i0))
    blocks.push({ block: from + b, name: SONG[from + b]?.name ?? 'tail', peak: +peak.toFixed(3), rmsDb: +(20 * Math.log10(rms + 1e-9)).toFixed(1), clip })
  }
  return { nan, blocks }
}

function wavBase64(buffer: AudioBuffer) {
  // 32-bit float WAV (format 3): no rounding and no clipping, for the release master
  const ch = buffer.numberOfChannels, len = buffer.length, sr = buffer.sampleRate
  const bytes = new Uint8Array(44 + len * ch * 4)
  const v = new DataView(bytes.buffer)
  const w = (o: number, s: string) => { for (let i = 0; i < s.length; i++) bytes[o + i] = s.charCodeAt(i) }
  w(0, 'RIFF'); v.setUint32(4, 36 + len * ch * 4, true); w(8, 'WAVE'); w(12, 'fmt ')
  v.setUint32(16, 16, true); v.setUint16(20, 3, true); v.setUint16(22, ch, true); v.setUint32(24, sr, true)
  v.setUint32(28, sr * ch * 4, true); v.setUint16(32, ch * 4, true); v.setUint16(34, 32, true); w(36, 'data'); v.setUint32(40, len * ch * 4, true)
  const data = [...Array(ch)].map((_, c) => buffer.getChannelData(c))
  let o = 44
  for (let i = 0; i < len; i++) for (let c = 0; c < ch; c++) { v.setFloat32(o, data[c][i], true); o += 4 }
  let bin = ''
  const chunk = 0x8000
  for (let i = 0; i < bytes.length; i += chunk) bin += String.fromCharCode(...bytes.subarray(i, i + chunk))
  return btoa(bin)
}

;(window as any).run = async (from: number, to: number, muted: Part[] = [], wav = true, tempo = TEMPO, raw = false) => {
  const r = await renderSong(from, to, muted, 44100, tempo, raw)
  const s = stats(r.buffer, from, r.step, r.start)
  return { ms: { scheduled: Math.round(r.scheduled), total: Math.round(r.total) }, duration: r.buffer.duration, ...s, wav: wav ? wavBase64(r.buffer) : null }
}

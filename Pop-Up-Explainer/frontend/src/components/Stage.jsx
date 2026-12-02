import { useEffect, useRef, useState } from 'react'
import { Pause, Play, RotateCcw } from 'lucide-react'
import { PopupEngine } from '../engine/PopupEngine.js'

const SPEEDS = [0.5, 1, 2]

export default function Stage({ scene, stepIndex, selected, highlight, onSelect }) {
  const hostRef = useRef(null)
  const labelsRef = useRef(null)
  const engineRef = useRef(null)
  const latest = useRef({ stepIndex, selected, highlight, onSelect })
  latest.current = { stepIndex, selected, highlight, onSelect }

  const [u, setU] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [speed, setSpeed] = useState(1)
  const [error, setError] = useState('')
  const speedRef = useRef(1)

  useEffect(() => {
    setError('')
    let engine
    try {
      engine = new PopupEngine({
        container: hostRef.current,
        labelLayer: labelsRef.current,
        scene,
        onSelect: (id) => latest.current.onSelect(id),
        onTick: (nextU, nextPlaying) => {
          setU(nextU)
          setPlaying(nextPlaying)
        },
      })
    } catch (err) {
      console.error(err)
      setError('Your browser could not start 3D graphics (WebGL). Try another browser or enable hardware acceleration.')
      return undefined
    }
    engineRef.current = engine
    engine.setSpeed(speedRef.current)
    engine.setStep(latest.current.stepIndex)
    return () => {
      engine.dispose()
      engineRef.current = null
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scene])

  useEffect(() => {
    speedRef.current = speed
    engineRef.current?.setSpeed(speed)
  }, [speed])

  useEffect(() => {
    engineRef.current?.setStep(stepIndex)
  }, [stepIndex, scene])

  useEffect(() => {
    engineRef.current?.setSelected(selected)
  }, [selected, scene])

  useEffect(() => {
    engineRef.current?.setHighlight(highlight)
  }, [highlight, scene])

  const toggle = () => engineRef.current?.setPlaying(!playing)

  return (
    <div className="relative h-full min-h-[460px] overflow-hidden rounded-3xl border-2 border-ink/80 bg-gradient-to-b from-[#fbf4e2] via-[#f3e7cc] to-[#e7d6b3] shadow-[4px_6px_0_rgba(42,36,56,0.18)]">
      <div ref={hostRef} className="absolute inset-0" />
      <div ref={labelsRef} className="pointer-events-none absolute inset-0 overflow-hidden" />

      {error && (
        <div className="absolute inset-0 grid place-items-center p-8 text-center text-sm text-ink-soft">
          <p className="max-w-sm">{error}</p>
        </div>
      )}

      <div className="absolute inset-x-3 bottom-3 flex items-center gap-3 rounded-2xl border-2 border-ink/80 bg-paper-card/95 px-3 py-2 shadow-[2px_3px_0_rgba(42,36,56,0.18)] backdrop-blur">
        <button
          type="button"
          onClick={toggle}
          title={playing ? 'Pause' : 'Play'}
          className="grid h-9 w-9 shrink-0 place-items-center rounded-full border-2 border-ink bg-coral text-white transition hover:brightness-105"
        >
          {playing ? <Pause size={16} fill="currentColor" /> : <Play size={16} fill="currentColor" className="ml-0.5" />}
        </button>

        <input
          type="range"
          min={0}
          max={1}
          step={0.001}
          value={u}
          onChange={(e) => engineRef.current?.setU(parseFloat(e.target.value))}
          aria-label="Position in the cycle"
          className="h-1.5 min-w-0 flex-1 cursor-pointer accent-[#e2553d]"
        />

        <div className="flex shrink-0 items-center overflow-hidden rounded-lg border border-ink/40 text-[12px] font-semibold">
          {SPEEDS.map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => setSpeed(s)}
              className={`px-2 py-1 transition ${speed === s ? 'bg-ink text-paper' : 'text-ink-soft hover:bg-paper-deep'}`}
            >
              {s}×
            </button>
          ))}
        </div>

        <button
          type="button"
          onClick={() => engineRef.current?.resetView()}
          title="Reset the view"
          className="grid h-9 w-9 shrink-0 place-items-center rounded-full border border-ink/40 text-ink-soft transition hover:bg-paper-deep hover:text-ink"
        >
          <RotateCcw size={15} />
        </button>
      </div>

      <p className="pointer-events-none absolute left-4 top-3 text-[11.5px] text-ink-soft/80">
        Drag to orbit · scroll to zoom · click a part to learn what it does
      </p>
    </div>
  )
}

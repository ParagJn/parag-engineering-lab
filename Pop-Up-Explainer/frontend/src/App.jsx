import { useCallback, useEffect, useState } from 'react'
import { AlertTriangle } from 'lucide-react'
import ConceptBar from './components/ConceptBar.jsx'
import Loading from './components/Loading.jsx'
import Stage from './components/Stage.jsx'
import StepPanel from './components/StepPanel.jsx'
import { generateScene, getExample, getStatus } from './lib/api.js'

export default function App() {
  const [scene, setScene] = useState(null)
  const [meta, setMeta] = useState('')
  const [stepIndex, setStepIndex] = useState(0)
  const [selected, setSelected] = useState(null)
  const [highlight, setHighlight] = useState(null)
  const [busy, setBusy] = useState(false)
  const [concept, setConcept] = useState('')
  const [error, setError] = useState('')
  const [configured, setConfigured] = useState(true)

  const show = useCallback((next, note) => {
    setScene(next)
    setMeta(note)
    setStepIndex(0)
    setSelected(null)
    setHighlight(null)
  }, [])

  const loadExample = useCallback(async () => {
    setError('')
    try {
      const data = await getExample()
      show(data.scene, 'Built-in example')
    } catch (err) {
      setError(err.message)
    }
  }, [show])

  useEffect(() => {
    getStatus()
      .then((s) => setConfigured(s.configured))
      .catch(() => {})
    loadExample()
  }, [loadExample])

  const generate = async (text) => {
    setBusy(true)
    setConcept(text)
    setError('')
    try {
      const data = await generateScene(text)
      show(data.scene, `${data.model} · ${data.seconds}s`)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  // Arrow keys step through the story.
  useEffect(() => {
    if (!scene || busy) return undefined
    const onKey = (e) => {
      if (e.target instanceof HTMLElement && ['INPUT', 'TEXTAREA'].includes(e.target.tagName) && e.target.type !== 'range') return
      if (e.key === 'ArrowRight') setStepIndex((i) => Math.min(scene.steps.length - 1, i + 1))
      if (e.key === 'ArrowLeft') setStepIndex((i) => Math.max(0, i - 1))
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [scene, busy])

  return (
    <div className="flex min-h-screen flex-col lg:h-screen">
      <ConceptBar busy={busy} configured={configured} onGenerate={generate} onExample={loadExample} />

      {!configured && (
        <div className="mx-auto mt-3 w-full max-w-[1500px] px-4 sm:px-6">
          <p className="rounded-xl border border-gold bg-gold/25 px-4 py-2 text-[13px] text-ink">
            IBM ICA is not configured. Copy <code>backend/.env.example</code> to <code>backend/.env</code> and add your endpoint and key to
            generate new concepts. The built-in engine example works without it.
          </p>
        </div>
      )}

      {error && (
        <div className="mx-auto mt-3 w-full max-w-[1500px] px-4 sm:px-6">
          <p className="flex items-start gap-2 rounded-xl border border-coral/60 bg-coral/10 px-4 py-2 text-[13px] text-ink">
            <AlertTriangle size={16} className="mt-0.5 shrink-0 text-coral" />
            {error}
          </p>
        </div>
      )}

      <main className="mx-auto grid w-full max-w-[1500px] flex-1 gap-5 px-4 py-5 sm:px-6 lg:min-h-0 lg:grid-cols-[minmax(0,1fr)_400px] lg:grid-rows-[minmax(0,1fr)]">
        <div className="min-h-[460px] lg:min-h-0">
          {busy ? (
            <Loading concept={concept} />
          ) : scene ? (
            <Stage scene={scene} stepIndex={stepIndex} selected={selected} highlight={highlight} onSelect={setSelected} />
          ) : (
            <div className="grid h-full min-h-[460px] place-items-center rounded-3xl border-2 border-dashed border-ink/30 text-sm text-ink-soft">
              Type a concept above to build its pop-up.
            </div>
          )}
        </div>

        {scene && !busy && (
          <StepPanel
            scene={scene}
            stepIndex={stepIndex}
            selected={selected}
            onStep={setStepIndex}
            onSelect={setSelected}
            onHighlight={setHighlight}
          />
        )}
      </main>

      {scene && !busy && meta && <p className="pb-3 text-center text-[11px] text-ink-soft/70">{meta}</p>}
    </div>
  )
}

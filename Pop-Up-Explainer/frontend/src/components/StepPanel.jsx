import { ChevronLeft, ChevronRight, Lightbulb } from 'lucide-react'
import ReactMarkdown from 'react-markdown'

export default function StepPanel({ scene, stepIndex, selected, onStep, onSelect, onHighlight }) {
  const step = scene.steps[stepIndex]
  const last = scene.steps.length - 1
  const partById = new Map(scene.parts.map((p) => [p.id, p]))
  const chips = step.focus.map((id) => partById.get(id)).filter((p) => p && !p.invisible)

  return (
    <aside className="flex min-h-0 flex-col gap-4 lg:overflow-y-auto lg:pr-1">
      <section className="rounded-3xl border-2 border-ink/80 bg-paper-card p-5 shadow-[4px_6px_0_rgba(42,36,56,0.18)]">
        <h2 className="font-display text-[24px] font-bold leading-tight text-ink">{scene.title}</h2>
        {scene.tagline && <p className="mt-1 text-[14px] text-ink-soft">{scene.tagline}</p>}
        {scene.overview && (
          <div className="prose-lite mt-3 border-t border-ink/15 pt-3 text-[14px] text-ink-soft">
            <ReactMarkdown>{scene.overview}</ReactMarkdown>
          </div>
        )}
      </section>

      <section className="rounded-3xl border-2 border-ink/80 bg-paper-card p-5 shadow-[4px_6px_0_rgba(42,36,56,0.18)]">
        <ol className="mb-4 flex flex-wrap gap-1.5">
          {scene.steps.map((s, i) => (
            <li key={i}>
              <button
                type="button"
                onClick={() => onStep(i)}
                title={s.title}
                className={`grid h-8 w-8 place-items-center rounded-full border-2 text-[13px] font-bold transition ${
                  i === stepIndex
                    ? 'border-ink bg-coral text-white shadow-[1px_2px_0_rgba(42,36,56,0.3)]'
                    : i < stepIndex
                      ? 'border-ink/50 bg-gold/70 text-ink'
                      : 'border-ink/30 bg-transparent text-ink-soft hover:border-ink/70'
                }`}
              >
                {i + 1}
              </button>
            </li>
          ))}
        </ol>

        <p className="text-[11px] font-semibold uppercase tracking-wider text-coral">
          Step {stepIndex + 1} of {scene.steps.length}
        </p>
        <h3 className="mt-0.5 font-display text-[21px] font-bold leading-tight text-ink">{step.title}</h3>
        <div className="prose-lite mt-2.5 text-[14.5px] text-ink">
          <ReactMarkdown>{step.text}</ReactMarkdown>
        </div>

        {chips.length > 0 && (
          <div className="mt-4">
            <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-ink-soft">Look at</p>
            <div className="flex flex-wrap gap-1.5">
              {chips.map((p) => (
                <button
                  key={p.id}
                  type="button"
                  onMouseEnter={() => onHighlight(p.id)}
                  onMouseLeave={() => onHighlight(null)}
                  onClick={() => onSelect(selected === p.id ? null : p.id)}
                  className={`flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[12.5px] font-medium transition ${
                    selected === p.id ? 'border-ink bg-ink text-paper' : 'border-ink/35 bg-paper hover:border-ink/70'
                  }`}
                >
                  <span className="h-2.5 w-2.5 rounded-full border border-ink/40" style={{ background: p.color }} />
                  {p.name}
                </button>
              ))}
            </div>
          </div>
        )}

        <div className="mt-5 flex items-center justify-between gap-2">
          <button
            type="button"
            disabled={stepIndex === 0}
            onClick={() => onStep(stepIndex - 1)}
            className="flex items-center gap-1 rounded-xl border-2 border-ink/60 px-3 py-2 text-[13.5px] font-semibold text-ink transition hover:bg-paper-deep disabled:opacity-35"
          >
            <ChevronLeft size={16} /> Back
          </button>
          <button
            type="button"
            disabled={stepIndex === last}
            onClick={() => onStep(stepIndex + 1)}
            className="flex items-center gap-1 rounded-xl border-2 border-ink bg-ink px-4 py-2 text-[13.5px] font-semibold text-paper transition hover:brightness-125 disabled:opacity-35"
          >
            Next <ChevronRight size={16} />
          </button>
        </div>
      </section>

      {scene.takeaways.length > 0 && (
        <section className="rounded-3xl border-2 border-ink/80 bg-gold/25 p-5 shadow-[4px_6px_0_rgba(42,36,56,0.18)]">
          <h3 className="mb-2 flex items-center gap-2 font-display text-[17px] font-bold text-ink">
            <Lightbulb size={17} className="text-coral" /> Remember
          </h3>
          <ul className="prose-lite text-[14px] text-ink">
            {scene.takeaways.map((t, i) => (
              <li key={i}>{t}</li>
            ))}
          </ul>
        </section>
      )}
    </aside>
  )
}

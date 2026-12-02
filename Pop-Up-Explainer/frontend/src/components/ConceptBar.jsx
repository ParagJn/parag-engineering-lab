import { useState } from 'react'
import { BookOpen, Sparkles } from 'lucide-react'

const SUGGESTIONS = [
  'How a mechanical clock keeps time',
  'How a refrigerator cools things down',
  'How a hydroelectric dam makes electricity',
  'How the heart pumps blood',
  'How a bicycle gear system works',
]

export default function ConceptBar({ busy, configured, onGenerate, onExample }) {
  const [text, setText] = useState('')

  const submit = (value) => {
    const concept = (value ?? text).trim()
    if (concept.length < 3 || busy) return
    setText(concept)
    onGenerate(concept)
  }

  return (
    <header className="mx-auto w-full max-w-[1500px] px-4 pt-5 sm:px-6">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-3">
        <div className="flex items-center gap-2.5">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-coral text-white shadow-[2px_3px_0_rgba(42,36,56,0.25)]">
            <BookOpen size={21} />
          </span>
          <div className="leading-tight">
            <h1 className="font-display text-[22px] font-bold text-ink">Pop-Up Explainer</h1>
            <p className="text-[12px] text-ink-soft">Ask how anything works. Watch it pop up.</p>
          </div>
        </div>

        <form
          className="flex min-w-[280px] flex-1 items-center gap-2"
          onSubmit={(e) => {
            e.preventDefault()
            submit()
          }}
        >
          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            maxLength={300}
            placeholder="What would you like to see? e.g. How does a jet engine work?"
            className="h-11 min-w-0 flex-1 rounded-xl border-2 border-ink/80 bg-paper-card px-4 text-[15px] text-ink shadow-[2px_3px_0_rgba(42,36,56,0.15)] outline-none placeholder:text-ink-soft/70 focus:border-coral"
          />
          <button
            type="submit"
            disabled={busy || text.trim().length < 3 || !configured}
            title={configured ? '' : 'IBM ICA is not configured in backend/.env'}
            className="flex h-11 items-center gap-2 rounded-xl border-2 border-ink bg-coral px-5 text-[15px] font-semibold text-white shadow-[2px_3px_0_rgba(42,36,56,0.3)] transition hover:brightness-105 active:translate-y-px disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Sparkles size={17} />
            {busy ? 'Designing…' : 'Pop it up'}
          </button>
        </form>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2 text-[12.5px]">
        <span className="text-ink-soft">Try:</span>
        <button
          type="button"
          onClick={onExample}
          disabled={busy}
          className="rounded-full border border-ink/70 bg-gold/80 px-3 py-1 font-medium text-ink transition hover:bg-gold disabled:opacity-50"
        >
          Four-stroke engine (built-in)
        </button>
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            type="button"
            disabled={busy || !configured}
            onClick={() => submit(s)}
            className="rounded-full border border-ink/25 bg-paper-card/80 px-3 py-1 text-ink-soft transition hover:border-ink/60 hover:text-ink disabled:opacity-50"
          >
            {s}
          </button>
        ))}
      </div>
    </header>
  )
}

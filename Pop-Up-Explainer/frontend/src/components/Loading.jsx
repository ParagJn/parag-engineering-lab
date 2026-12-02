import { useEffect, useState } from 'react'

const MESSAGES = [
  'Sketching the parts…',
  'Working out how it really moves…',
  'Checking the sizes so nothing collides…',
  'Timing every moving part…',
  'Writing the explanation…',
  'Gluing the last tabs…',
]

export default function Loading({ concept }) {
  const [seconds, setSeconds] = useState(0)

  useEffect(() => {
    const id = setInterval(() => setSeconds((s) => s + 1), 1000)
    return () => clearInterval(id)
  }, [])

  const message = MESSAGES[Math.min(MESSAGES.length - 1, Math.floor(seconds / 9))]

  return (
    <div className="grid h-full min-h-[460px] place-items-center rounded-3xl border-2 border-ink/80 bg-paper-card p-8 text-center shadow-[4px_6px_0_rgba(42,36,56,0.18)]">
      <div>
        <div className="mx-auto mb-6 flex h-24 w-32 items-center justify-center">
          <div className="relative h-20 w-14">
            <div className="absolute inset-0 rounded-sm border-2 border-ink/70 bg-paper-deep" />
            <div className="fold-page absolute inset-0 rounded-sm border-2 border-ink bg-coral/80" />
          </div>
        </div>
        <p className="font-display text-xl font-bold text-ink">{message}</p>
        <p className="mx-auto mt-2 max-w-md text-sm text-ink-soft">
          Designing a pop-up for <span className="font-semibold text-ink">“{concept}”</span>. A detailed model takes the AI one to two
          minutes.
        </p>
        <p className="mt-4 text-xs tabular-nums text-ink-soft/80">{seconds}s</p>
      </div>
    </div>
  )
}

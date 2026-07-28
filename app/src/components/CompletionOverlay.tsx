import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import confetti from 'canvas-confetti'
import type { PuzzleTemplate } from '../types/puzzle'
import { downloadPaintingPng } from '../lib/exportPng'

export default function CompletionOverlay({ template }: { template: PuzzleTemplate }) {
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    const shots = [
      { particleCount: 90, spread: 75, origin: { y: 0.7 } },
      { particleCount: 60, spread: 100, origin: { x: 0.2, y: 0.5 } },
      { particleCount: 60, spread: 100, origin: { x: 0.8, y: 0.5 } },
    ]
    const timers = shots.map((s, i) => setTimeout(() => confetti(s), i * 350))
    return () => timers.forEach(clearTimeout)
  }, [])

  const save = async () => {
    setSaving(true)
    try {
      await downloadPaintingPng(template)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="pointer-events-none absolute inset-x-0 bottom-20 flex justify-center px-4">
      <div className="pointer-events-auto w-full max-w-sm rounded-3xl bg-white/95 p-5 text-center shadow-xl backdrop-blur">
        <p className="text-2xl">🎉</p>
        <h2 className="mt-1 text-xl font-bold text-stone-800">Masterpiece complete!</h2>
        <p className="mt-1 text-sm text-stone-500">
          You painted the {template.title} — {template.place}.
        </p>
        {template.credit && (
          <p className="mt-1 text-xs text-stone-400">
            📷 Photo by{' '}
            <a
              href={template.credit.url}
              target="_blank"
              rel="noreferrer"
              className="underline hover:text-stone-600"
            >
              {template.credit.photographer}
            </a>{' '}
            on Unsplash
          </p>
        )}
        <div className="mt-4 flex justify-center gap-2">
          <button
            onClick={save}
            disabled={saving}
            className="rounded-full bg-stone-800 px-4 py-2 text-sm font-semibold text-white hover:bg-stone-700 disabled:opacity-50"
          >
            {saving ? 'Saving…' : 'Save image'}
          </button>
          <Link
            to="/gallery"
            className="rounded-full bg-stone-100 px-4 py-2 text-sm font-semibold text-stone-700 hover:bg-stone-200"
          >
            My gallery
          </Link>
          <Link
            to="/"
            className="rounded-full bg-stone-100 px-4 py-2 text-sm font-semibold text-stone-700 hover:bg-stone-200"
          >
            More art
          </Link>
        </div>
      </div>
    </div>
  )
}

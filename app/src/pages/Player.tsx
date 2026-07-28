import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import type { PuzzleTemplate, Region } from '../types/puzzle'
import { fetchTemplate } from '../lib/catalog'
import { useProgressStore } from '../stores/progress'
import PuzzleCanvas from '../components/PuzzleCanvas'
import PaletteBar from '../components/PaletteBar'
import CompletionOverlay from '../components/CompletionOverlay'

export default function Player() {
  const { id = '' } = useParams()
  const [template, setTemplate] = useState<PuzzleTemplate | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [selectedColor, setSelectedColor] = useState(0)
  const [wrongRegion, setWrongRegion] = useState<{ id: number; seq: number } | null>(null)
  const [focusRequest, setFocusRequest] = useState<{ region: Region; seq: number } | null>(null)
  const wrongTimer = useRef<ReturnType<typeof setTimeout> | null>(null)

  const fillRegion = useProgressStore((s) => s.fillRegion)
  const resetPuzzle = useProgressStore((s) => s.resetPuzzle)
  const progress = useProgressStore((s) => s.progress[id])

  useEffect(() => {
    fetchTemplate(id).then(setTemplate).catch((e: Error) => setError(e.message))
  }, [id])

  const filled = useMemo(() => new Set(progress?.filled ?? []), [progress?.filled])
  const completed = template !== null && filled.size >= template.regions.length

  // pick the first color that still has work, initially and whenever one finishes
  useEffect(() => {
    if (!template || completed) return
    const hasWork = (ci: number) => template.regions.some((r) => r.color === ci && !filled.has(r.id))
    if (!hasWork(selectedColor)) {
      const next = template.palette.findIndex((_, ci) => hasWork(ci))
      if (next >= 0) setSelectedColor(next)
    }
  }, [template, filled, selectedColor, completed])

  const onTapRegion = (regionId: number) => {
    if (!template || completed) return
    const region = template.regions[regionId]
    if (!region || filled.has(regionId)) return
    if (region.color === selectedColor) {
      fillRegion(id, regionId, template.regions.length)
    } else {
      if (wrongTimer.current) clearTimeout(wrongTimer.current)
      setWrongRegion((w) => ({ id: regionId, seq: (w?.seq ?? 0) + 1 }))
      wrongTimer.current = setTimeout(() => setWrongRegion(null), 500)
    }
  }

  const findNext = () => {
    if (!template) return
    const candidates = template.regions.filter((r) => r.color === selectedColor && !filled.has(r.id))
    if (candidates.length === 0) return
    // biggest unfilled region of the selected color is the friendliest target
    const target = candidates.reduce((a, b) => (a.label.r >= b.label.r ? a : b))
    setFocusRequest((f) => ({ region: target, seq: (f?.seq ?? 0) + 1 }))
  }

  const percent = template ? Math.floor((filled.size / template.regions.length) * 100) : 0

  if (error)
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-[#faf7f1]">
        <p className="text-stone-600">{error}</p>
        <Link to="/" className="text-amber-600 underline">
          Back to gallery
        </Link>
      </div>
    )

  return (
    <div className="flex h-dvh flex-col bg-[#faf7f1]">
      <div className="z-10 flex items-center justify-between gap-2 border-b border-stone-200/70 bg-[#faf7f1] px-3 py-2">
        <Link
          to="/"
          className="rounded-full bg-stone-200 px-3 py-1.5 text-sm font-semibold text-stone-700 hover:bg-stone-300"
        >
          ← Back
        </Link>
        <div className="min-w-0 text-center">
          <h1 className="truncate text-sm font-bold text-stone-800">{template?.title ?? '…'}</h1>
          <p className="text-xs text-stone-500">{percent}% painted</p>
        </div>
        <div className="flex gap-1.5">
          <button
            onClick={findNext}
            disabled={!template || completed}
            title="Find the next region for the selected color"
            className="rounded-full bg-amber-500 px-3 py-1.5 text-sm font-semibold text-white hover:bg-amber-600 disabled:opacity-40"
          >
            🔍 Next
          </button>
          <button
            onClick={() => {
              if (window.confirm('Start this painting over? Your progress on it will be erased.'))
                resetPuzzle(id)
            }}
            disabled={!progress || filled.size === 0}
            title="Start over"
            className="rounded-full bg-stone-200 px-3 py-1.5 text-sm text-stone-600 hover:bg-stone-300 disabled:opacity-40"
          >
            ↺
          </button>
        </div>
      </div>

      <div className="relative flex-1">
        {template ? (
          <PuzzleCanvas
            template={template}
            filled={filled}
            selectedColor={selectedColor}
            wrongRegion={wrongRegion}
            completed={completed}
            focusRequest={focusRequest}
            onTapRegion={onTapRegion}
          />
        ) : (
          <p className="absolute inset-0 flex items-center justify-center text-stone-400">Loading…</p>
        )}
        {template && completed && <CompletionOverlay template={template} />}
      </div>

      {template && !completed && (
        <div className="z-10 border-t border-stone-200/70 bg-[#faf7f1]">
          <PaletteBar
            template={template}
            filled={filled}
            selectedColor={selectedColor}
            onSelect={setSelectedColor}
          />
        </div>
      )}
    </div>
  )
}

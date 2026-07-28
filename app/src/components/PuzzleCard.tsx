import { Link } from 'react-router-dom'
import type { ManifestPuzzle } from '../types/puzzle'
import { outlineUrl, thumbnailUrl } from '../lib/catalog'
import { percentOf, type PuzzleProgress } from '../stores/progress'
import { unlockLabel } from '../lib/unlocks'

interface Props {
  puzzle: ManifestPuzzle
  progress: PuzzleProgress | undefined
  unlocked: boolean
}

const DIFFICULTY_STYLE: Record<string, string> = {
  easy: 'bg-emerald-100 text-emerald-700',
  medium: 'bg-amber-100 text-amber-700',
  hard: 'bg-rose-100 text-rose-700',
}

export default function PuzzleCard({ puzzle, progress, unlocked }: Props) {
  const completed = Boolean(progress?.completedAt)
  const percent = percentOf(progress)
  const image = completed ? thumbnailUrl(puzzle.id) : outlineUrl(puzzle.id)

  const card = (
    <div
      className={`group relative overflow-hidden rounded-3xl bg-white shadow-sm ring-1 ring-stone-200/60 transition ${
        unlocked ? 'hover:-translate-y-1 hover:shadow-lg' : ''
      }`}
    >
      <div className="relative aspect-[4/5] overflow-hidden">
        <img
          src={image}
          alt={puzzle.title}
          loading="lazy"
          className={`h-full w-full object-cover ${unlocked ? '' : 'opacity-40 blur-[1px]'}`}
        />
        {!unlocked && (
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-1 bg-stone-100/60 px-4 text-center">
            <span className="text-2xl" aria-hidden>
              🔒
            </span>
            <span className="text-xs font-medium text-stone-600">{unlockLabel(puzzle)}</span>
          </div>
        )}
        {completed && (
          <span className="absolute right-2 top-2 rounded-full bg-emerald-500 px-2 py-0.5 text-xs font-bold text-white shadow">
            ✓ Done
          </span>
        )}
        {!completed && unlocked && percent > 0 && (
          <div className="absolute inset-x-0 bottom-0 h-1.5 bg-stone-200/80">
            <div className="h-full bg-amber-500" style={{ width: `${percent}%` }} />
          </div>
        )}
      </div>
      <div className="flex items-start justify-between gap-2 p-3">
        <div>
          <h3 className="text-sm font-bold text-stone-800">{puzzle.title}</h3>
          <p className="text-xs text-stone-500">{puzzle.place}</p>
          {puzzle.credit && (
            <p className="mt-0.5 text-[10px] text-stone-400">📷 {puzzle.credit.photographer} / Unsplash</p>
          )}
        </div>
        <span
          className={`mt-0.5 shrink-0 rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${DIFFICULTY_STYLE[puzzle.difficulty]}`}
        >
          {puzzle.difficulty}
        </span>
      </div>
    </div>
  )

  return unlocked ? <Link to={`/puzzle/${puzzle.id}`}>{card}</Link> : card
}

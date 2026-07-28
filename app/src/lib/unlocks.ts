import type { Manifest, ManifestPuzzle } from '../types/puzzle'
import type { PuzzleProgress } from '../stores/progress'

export function isUnlocked(
  puzzle: ManifestPuzzle,
  progress: Record<string, PuzzleProgress>,
  manifest: Manifest,
): boolean {
  const rule = puzzle.unlock
  if (!rule) return true
  const completedIds = Object.keys(progress).filter((id) => progress[id].completedAt)
  if (rule.type === 'total') return completedIds.length >= rule.count
  const byContinent = new Set(
    manifest.puzzles.filter((p) => p.continent === rule.continent).map((p) => p.id),
  )
  return completedIds.filter((id) => byContinent.has(id)).length >= rule.count
}

export function unlockLabel(puzzle: ManifestPuzzle): string {
  const rule = puzzle.unlock
  if (!rule) return ''
  return rule.type === 'total'
    ? `Complete ${rule.count} paintings to unlock`
    : `Complete ${rule.count} paintings in ${rule.continent} to unlock`
}

import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export interface PuzzleProgress {
  /** ids of regions painted with the correct color */
  filled: number[]
  /** total regions in the puzzle, recorded so percent works without the template */
  total: number
  completedAt: string | null
  updatedAt: number
}

interface ProgressState {
  progress: Record<string, PuzzleProgress>
  /** puzzle ids with local changes not yet pushed to Supabase */
  dirty: string[]
  fillRegion: (puzzleId: string, regionId: number, total: number) => void
  resetPuzzle: (puzzleId: string) => void
  /** union-merge rows fetched from Supabase into local state; returns ids where local has extra progress */
  mergeRemote: (rows: { puzzle_id: string; filled: number[]; completed_at: string | null; updated_at: string; total: number }[]) => string[]
  clearDirty: (ids: string[]) => void
}

export const percentOf = (p: PuzzleProgress | undefined): number =>
  !p || p.total === 0 ? 0 : Math.floor((p.filled.length / p.total) * 100)

export const useProgressStore = create<ProgressState>()(
  persist(
    (set, get) => ({
      progress: {},
      dirty: [],

      fillRegion: (puzzleId, regionId, total) => {
        const prev = get().progress[puzzleId] ?? { filled: [], total, completedAt: null, updatedAt: 0 }
        if (prev.filled.includes(regionId)) return
        const filled = [...prev.filled, regionId]
        const completedAt =
          filled.length >= total ? (prev.completedAt ?? new Date().toISOString()) : prev.completedAt
        set((s) => ({
          progress: { ...s.progress, [puzzleId]: { filled, total, completedAt, updatedAt: Date.now() } },
          dirty: s.dirty.includes(puzzleId) ? s.dirty : [...s.dirty, puzzleId],
        }))
      },

      resetPuzzle: (puzzleId) =>
        set((s) => ({
          progress: {
            ...s.progress,
            [puzzleId]: { filled: [], total: s.progress[puzzleId]?.total ?? 0, completedAt: null, updatedAt: Date.now() },
          },
          dirty: s.dirty.includes(puzzleId) ? s.dirty : [...s.dirty, puzzleId],
        })),

      mergeRemote: (rows) => {
        const local = get().progress
        const merged: Record<string, PuzzleProgress> = { ...local }
        const localAhead: string[] = []
        for (const row of rows) {
          const mine = local[row.puzzle_id]
          const union = new Set<number>([...(mine?.filled ?? []), ...row.filled])
          const total = Math.max(mine?.total ?? 0, row.total)
          merged[row.puzzle_id] = {
            filled: [...union],
            total,
            completedAt:
              mine?.completedAt ?? row.completed_at ?? (total > 0 && union.size >= total ? new Date().toISOString() : null),
            updatedAt: Date.now(),
          }
          if (union.size > row.filled.length) localAhead.push(row.puzzle_id)
        }
        // puzzles only known locally must be pushed too
        const remoteIds = new Set(rows.map((r) => r.puzzle_id))
        for (const id of Object.keys(local)) {
          if (!remoteIds.has(id) && local[id].filled.length > 0) localAhead.push(id)
        }
        set({ progress: merged })
        return localAhead
      },

      clearDirty: (ids) => set((s) => ({ dirty: s.dirty.filter((d) => !ids.includes(d)) })),
    }),
    {
      name: 'pwn-progress',
      partialize: (s) => ({ progress: s.progress, dirty: s.dirty }),
    },
  ),
)

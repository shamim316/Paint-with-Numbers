import { supabase } from './supabase'
import { percentOf, useProgressStore } from '../stores/progress'
import { useAuthStore } from '../stores/auth'

const SYNC_DEBOUNCE_MS = 3000
let timer: ReturnType<typeof setTimeout> | null = null

async function pushDirty() {
  if (!supabase) return
  const session = useAuthStore.getState().session
  if (!session) return
  const { progress, dirty, clearDirty } = useProgressStore.getState()
  if (dirty.length === 0) return

  const rows = dirty
    .filter((id) => progress[id])
    .map((id) => ({
      user_id: session.user.id,
      puzzle_id: id,
      filled: progress[id].filled,
      total: progress[id].total,
      percent: percentOf(progress[id]),
      completed_at: progress[id].completedAt,
      updated_at: new Date().toISOString(),
    }))
  if (rows.length === 0) return

  const { error } = await supabase.from('puzzle_progress').upsert(rows)
  if (!error) clearDirty(rows.map((r) => r.puzzle_id))
}

function scheduleSync() {
  if (timer) clearTimeout(timer)
  timer = setTimeout(() => void pushDirty(), SYNC_DEBOUNCE_MS)
}

/** Fetch remote progress, union-merge with local, push back anything local-only. */
async function mergeOnSignIn() {
  if (!supabase) return
  const { data, error } = await supabase
    .from('puzzle_progress')
    .select('puzzle_id, filled, total, completed_at, updated_at')
  if (error || !data) return
  const localAhead = useProgressStore.getState().mergeRemote(data)
  if (localAhead.length > 0) {
    const { progress, dirty } = useProgressStore.getState()
    useProgressStore.setState({ dirty: [...new Set([...dirty, ...localAhead.filter((id) => progress[id])])] })
    await pushDirty()
  }
}

/** Wire up background sync. Call once at app start; no-op without Supabase config. */
export function initSync() {
  if (!supabase) return

  useProgressStore.subscribe((state, prev) => {
    if (state.dirty.length > 0 && state.dirty !== prev.dirty) scheduleSync()
  })

  supabase.auth.onAuthStateChange((event) => {
    if (event === 'SIGNED_IN' || event === 'INITIAL_SESSION') void mergeOnSignIn()
  })

  // flush pending changes when the tab is hidden or closed
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') void pushDirty()
  })
}

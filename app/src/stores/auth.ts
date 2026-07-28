import { create } from 'zustand'
import type { Session } from '@supabase/supabase-js'
import { supabase } from '../lib/supabase'

interface AuthState {
  session: Session | null
  ready: boolean
  signOut: () => Promise<void>
}

export const useAuthStore = create<AuthState>((set) => {
  if (supabase) {
    supabase.auth.getSession().then(({ data }) => set({ session: data.session, ready: true }))
    supabase.auth.onAuthStateChange((_event, session) => set({ session, ready: true }))
  }
  return {
    session: null,
    ready: !supabase,
    signOut: async () => {
      await supabase?.auth.signOut()
    },
  }
})

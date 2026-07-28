import { Link } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuthStore } from '../stores/auth'

export default function Header() {
  const { session, signOut } = useAuthStore()

  return (
    <header className="sticky top-0 z-20 border-b border-stone-200/70 bg-[#faf7f1]/90 backdrop-blur">
      <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3">
        <Link to="/" className="flex items-center gap-2 text-lg font-bold text-stone-800">
          <span aria-hidden>🎨</span> Painted Landmarks
        </Link>
        <nav className="flex items-center gap-3 text-sm font-medium">
          <Link to="/gallery" className="text-stone-600 hover:text-stone-900">
            My gallery
          </Link>
          {supabase &&
            (session ? (
              <button
                onClick={() => void signOut()}
                className="rounded-full bg-stone-200 px-3 py-1.5 text-stone-700 hover:bg-stone-300"
                title={session.user.email ?? undefined}
              >
                Sign out
              </button>
            ) : (
              <Link
                to="/auth"
                className="rounded-full bg-stone-800 px-3 py-1.5 text-white hover:bg-stone-700"
              >
                Sign in
              </Link>
            ))}
        </nav>
      </div>
    </header>
  )
}

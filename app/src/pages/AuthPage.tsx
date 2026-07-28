import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import Header from '../components/Header'

export default function AuthPage() {
  const navigate = useNavigate()
  const [mode, setMode] = useState<'signin' | 'signup'>('signin')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<string | null>(null)

  const sb = supabase
  if (!sb)
    return (
      <div className="min-h-screen bg-[#faf7f1]">
        <Header />
        <main className="mx-auto max-w-sm px-4 py-16 text-center text-stone-600">
          <p>
            Accounts aren&rsquo;t configured on this deployment. You can still paint as a guest —
            progress is saved on this device.
          </p>
          <Link to="/" className="mt-4 inline-block text-amber-600 underline">
            Back to gallery
          </Link>
        </main>
      </div>
    )

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setMessage(null)
    try {
      if (mode === 'signin') {
        const { error } = await sb.auth.signInWithPassword({ email, password })
        if (error) throw error
        navigate('/')
      } else {
        const { data, error } = await sb.auth.signUp({ email, password })
        if (error) throw error
        if (data.session) navigate('/')
        else setMessage('Check your email to confirm your account, then sign in.')
      }
    } catch (err) {
      setMessage(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#faf7f1]">
      <Header />
      <main className="mx-auto max-w-sm px-4 py-12">
        <h1 className="text-center text-2xl font-bold text-stone-800">
          {mode === 'signin' ? 'Welcome back' : 'Create an account'}
        </h1>
        <p className="mt-1 text-center text-sm text-stone-500">
          Keep your paintings in sync across devices.
        </p>
        <form onSubmit={submit} className="mt-6 space-y-3">
          <input
            type="email"
            required
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full rounded-2xl border border-stone-300 bg-white px-4 py-2.5 text-stone-800 outline-none focus:border-amber-500"
          />
          <input
            type="password"
            required
            minLength={6}
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full rounded-2xl border border-stone-300 bg-white px-4 py-2.5 text-stone-800 outline-none focus:border-amber-500"
          />
          <button
            type="submit"
            disabled={busy}
            className="w-full rounded-2xl bg-stone-800 py-2.5 font-semibold text-white hover:bg-stone-700 disabled:opacity-50"
          >
            {busy ? 'Please wait…' : mode === 'signin' ? 'Sign in' : 'Sign up'}
          </button>
        </form>
        {message && <p className="mt-3 text-center text-sm text-rose-600">{message}</p>}
        <button
          onClick={() => setMode(mode === 'signin' ? 'signup' : 'signin')}
          className="mt-4 w-full text-center text-sm text-amber-600 hover:underline"
        >
          {mode === 'signin' ? 'New here? Create an account' : 'Already have an account? Sign in'}
        </button>
      </main>
    </div>
  )
}

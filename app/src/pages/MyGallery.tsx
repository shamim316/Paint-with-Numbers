import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import type { Manifest } from '../types/puzzle'
import { fetchManifest, fetchTemplate, thumbnailUrl } from '../lib/catalog'
import { useProgressStore } from '../stores/progress'
import { downloadPaintingPng } from '../lib/exportPng'
import Header from '../components/Header'

export default function MyGallery() {
  const [manifest, setManifest] = useState<Manifest | null>(null)
  const [savingId, setSavingId] = useState<string | null>(null)
  const progress = useProgressStore((s) => s.progress)

  useEffect(() => {
    void fetchManifest().then(setManifest)
  }, [])

  const completed =
    manifest?.puzzles.filter((p) => progress[p.id]?.completedAt) ?? []

  const save = async (id: string) => {
    setSavingId(id)
    try {
      await downloadPaintingPng(await fetchTemplate(id))
    } finally {
      setSavingId(null)
    }
  }

  return (
    <div className="min-h-screen bg-[#faf7f1]">
      <Header />
      <main className="mx-auto max-w-5xl px-4 pb-16">
        <section className="py-8 text-center">
          <h1 className="text-3xl font-extrabold text-stone-800">My gallery</h1>
          <p className="mt-2 text-stone-500">Every landmark you&rsquo;ve painted.</p>
        </section>

        {completed.length === 0 ? (
          <div className="py-12 text-center text-stone-500">
            <p className="text-4xl" aria-hidden>
              🖼️
            </p>
            <p className="mt-2">Nothing here yet — finish your first painting to hang it.</p>
            <Link
              to="/"
              className="mt-4 inline-block rounded-full bg-stone-800 px-5 py-2 font-semibold text-white hover:bg-stone-700"
            >
              Start painting
            </Link>
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
            {completed.map((p) => (
              <div
                key={p.id}
                className="overflow-hidden rounded-3xl bg-white shadow-sm ring-1 ring-stone-200/60"
              >
                <img src={thumbnailUrl(p.id)} alt={p.title} className="aspect-[4/5] w-full object-cover" />
                <div className="p-3">
                  <h3 className="text-sm font-bold text-stone-800">{p.title}</h3>
                  <p className="text-xs text-stone-500">
                    Finished {new Date(progress[p.id].completedAt!).toLocaleDateString()}
                  </p>
                  <button
                    onClick={() => void save(p.id)}
                    disabled={savingId === p.id}
                    className="mt-2 w-full rounded-full bg-stone-100 py-1.5 text-xs font-semibold text-stone-700 hover:bg-stone-200 disabled:opacity-50"
                  >
                    {savingId === p.id ? 'Saving…' : 'Download PNG'}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  )
}

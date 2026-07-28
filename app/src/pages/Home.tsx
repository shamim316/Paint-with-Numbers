import { useEffect, useState } from 'react'
import type { Manifest } from '../types/puzzle'
import { fetchManifest } from '../lib/catalog'
import { useProgressStore } from '../stores/progress'
import { isUnlocked } from '../lib/unlocks'
import Header from '../components/Header'
import PuzzleCard from '../components/PuzzleCard'

const CONTINENT_ORDER = ['Europe', 'Asia', 'Africa', 'North America', 'South America', 'Oceania']

export default function Home() {
  const [manifest, setManifest] = useState<Manifest | null>(null)
  const [error, setError] = useState<string | null>(null)
  const progress = useProgressStore((s) => s.progress)

  useEffect(() => {
    fetchManifest().then(setManifest).catch((e: Error) => setError(e.message))
  }, [])

  const completedCount = Object.values(progress).filter((p) => p.completedAt).length

  return (
    <div className="min-h-screen bg-[#faf7f1]">
      <Header />
      <main className="mx-auto max-w-5xl px-4 pb-16">
        <section className="py-8 text-center">
          <h1 className="text-3xl font-extrabold tracking-tight text-stone-800 sm:text-4xl">
            Paint the world&rsquo;s landmarks
          </h1>
          <p className="mx-auto mt-2 max-w-md text-stone-500">
            Pick a color, tap the matching numbers, and watch famous places come to life.
          </p>
          {completedCount > 0 && (
            <p className="mt-3 text-sm font-medium text-amber-600">
              🏆 {completedCount} painting{completedCount === 1 ? '' : 's'} completed
            </p>
          )}
        </section>

        {error && <p className="text-center text-rose-600">{error}</p>}
        {!manifest && !error && <p className="text-center text-stone-400">Loading…</p>}

        {manifest &&
          CONTINENT_ORDER.filter((c) => manifest.puzzles.some((p) => p.continent === c)).map(
            (continent) => (
              <section key={continent} className="mt-8">
                <h2 className="mb-3 text-lg font-bold text-stone-700">{continent}</h2>
                <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
                  {manifest.puzzles
                    .filter((p) => p.continent === continent)
                    .map((p) => (
                      <PuzzleCard
                        key={p.id}
                        puzzle={p}
                        progress={progress[p.id]}
                        unlocked={isUnlocked(p, progress, manifest)}
                      />
                    ))}
                </div>
              </section>
            ),
          )}
      </main>
    </div>
  )
}

import type { Manifest, PuzzleTemplate } from '../types/puzzle'

let manifestCache: Manifest | null = null
const templateCache = new Map<string, PuzzleTemplate>()

export async function fetchManifest(): Promise<Manifest> {
  if (manifestCache) return manifestCache
  const res = await fetch('/puzzles/manifest.json')
  if (!res.ok) throw new Error('Failed to load puzzle catalog')
  manifestCache = (await res.json()) as Manifest
  return manifestCache
}

export async function fetchTemplate(id: string): Promise<PuzzleTemplate> {
  const cached = templateCache.get(id)
  if (cached) return cached
  const res = await fetch(`/puzzles/${id}/template.json`)
  if (!res.ok) throw new Error(`Failed to load puzzle "${id}"`)
  const template = (await res.json()) as PuzzleTemplate
  templateCache.set(id, template)
  return template
}

export const thumbnailUrl = (id: string) => `/puzzles/${id}/thumbnail.webp`
export const outlineUrl = (id: string) => `/puzzles/${id}/outline.webp`

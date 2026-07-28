export interface RegionLabel {
  x: number
  y: number
  /** inradius of the region at the label point, in template units */
  r: number
}

export interface Region {
  id: number
  /** index into the template palette */
  color: number
  /** SVG path data (outer contour + holes, evenodd) */
  path: string
  label: RegionLabel
}

export interface PhotoCredit {
  photographer: string
  url: string
}

export interface PuzzleTemplate {
  id: string
  title: string
  place: string
  continent: string
  difficulty: 'easy' | 'medium' | 'hard'
  width: number
  height: number
  credit?: PhotoCredit | null
  palette: string[]
  regions: Region[]
}

export type UnlockRule =
  | { type: 'continent'; continent: string; count: number }
  | { type: 'total'; count: number }

export interface ManifestPuzzle {
  id: string
  title: string
  place: string
  continent: string
  difficulty: 'easy' | 'medium' | 'hard'
  regionCount: number
  colorCount: number
  unlock?: UnlockRule
  credit?: PhotoCredit | null
}

export interface Manifest {
  puzzles: ManifestPuzzle[]
}

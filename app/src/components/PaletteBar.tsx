import { useMemo } from 'react'
import type { PuzzleTemplate } from '../types/puzzle'

interface Props {
  template: PuzzleTemplate
  filled: ReadonlySet<number>
  selectedColor: number
  onSelect: (colorIndex: number) => void
}

function textColorFor(hex: string): string {
  const r = parseInt(hex.slice(1, 3), 16)
  const g = parseInt(hex.slice(3, 5), 16)
  const b = parseInt(hex.slice(5, 7), 16)
  return 0.299 * r + 0.587 * g + 0.114 * b > 150 ? '#3d3a33' : '#ffffff'
}

export default function PaletteBar({ template, filled, selectedColor, onSelect }: Props) {
  const remaining = useMemo(() => {
    const counts = template.palette.map(() => 0)
    for (const r of template.regions) if (!filled.has(r.id)) counts[r.color]++
    return counts
  }, [template, filled])

  return (
    <div className="flex gap-2 overflow-x-auto px-3 py-2" role="listbox" aria-label="Colors">
      {template.palette.map((hex, ci) => {
        const done = remaining[ci] === 0
        const selected = ci === selectedColor
        return (
          <button
            key={ci}
            role="option"
            aria-selected={selected}
            disabled={done}
            onClick={() => onSelect(ci)}
            className={`relative flex h-14 w-14 shrink-0 flex-col items-center justify-center rounded-2xl transition-all ${
              selected ? 'scale-110 ring-2 ring-offset-2 ring-stone-700' : ''
            } ${done ? 'opacity-35' : 'hover:scale-105'}`}
            style={{ backgroundColor: hex, color: textColorFor(hex) }}
          >
            <span className="text-lg font-bold leading-none">{done ? '✓' : ci + 1}</span>
            {!done && <span className="mt-0.5 text-[10px] leading-none opacity-80">{remaining[ci]}</span>}
          </button>
        )
      })}
    </div>
  )
}

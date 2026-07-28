import { memo, useEffect } from 'react'
import type { PuzzleTemplate, Region } from '../types/puzzle'
import { usePanZoom } from '../hooks/usePanZoom'

interface Props {
  template: PuzzleTemplate
  filled: ReadonlySet<number>
  selectedColor: number
  wrongRegion: { id: number; seq: number } | null
  completed: boolean
  /** bump seq to pan/zoom onto a region programmatically */
  focusRequest: { region: Region; seq: number } | null
  onTapRegion: (regionId: number) => void
}

const MIN_LABEL_SCREEN_PX = 7

/** One puzzle region. Memoized: only re-renders when its own state flips. */
const RegionPath = memo(function RegionPath({
  region,
  color,
  isFilled,
  isHint,
  wrongSeq,
  completed,
}: {
  region: Region
  color: string
  isFilled: boolean
  isHint: boolean
  /** 0 when not wrong; a fresh seq re-mounts to replay the flash animation */
  wrongSeq: number
  completed: boolean
}) {
  return (
    <path
      key={wrongSeq}
      data-region={isFilled || completed ? undefined : region.id}
      d={region.path}
      fillRule="evenodd"
      fill={isFilled ? color : isHint ? '#f3ecdb' : '#ffffff'}
      stroke={isFilled ? color : isHint ? '#c0a86e' : '#d5cfc4'}
      strokeWidth={isFilled ? 1.2 : isHint ? 2 : 1}
      vectorEffect={isFilled ? undefined : 'non-scaling-stroke'}
      className={wrongSeq > 0 ? 'region-wrong' : isFilled ? 'region-filled' : undefined}
    />
  )
})

export default function PuzzleCanvas({
  template,
  filled,
  selectedColor,
  wrongRegion,
  completed,
  focusRequest,
  onTapRegion,
}: Props) {
  const { containerRef, view, animated, focusOn } = usePanZoom({
    contentWidth: template.width,
    contentHeight: template.height,
    onTap: (e) => {
      const target = e.target as Element | null
      const idAttr = target?.getAttribute?.('data-region')
      if (idAttr != null) onTapRegion(Number(idAttr))
    },
  })

  useEffect(() => {
    if (!focusRequest) return
    const { label } = focusRequest.region
    // zoom so the region's inradius spans ~48 screen px, within sane bounds
    focusOn(label.x, label.y, Math.min(4, Math.max(0.5, 48 / Math.max(label.r, 6))))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [focusRequest?.seq])

  return (
    <div
      ref={containerRef}
      className="absolute inset-0 touch-none overflow-hidden bg-[#efe9df] select-none cursor-grab active:cursor-grabbing"
    >
      <svg width="100%" height="100%" className="block">
        <g
          style={{
            transform: `translate(${view.tx}px, ${view.ty}px) scale(${view.scale})`,
            transformOrigin: '0 0',
            transition: animated ? 'transform 0.45s ease' : 'none',
          }}
        >
          <rect
            x={-8}
            y={-8}
            width={template.width + 16}
            height={template.height + 16}
            rx={6}
            fill="#ffffff"
            className="drop-shadow-md"
          />
          {template.regions.map((r) => (
            <RegionPath
              key={r.id}
              region={r}
              color={template.palette[r.color]}
              isFilled={filled.has(r.id)}
              isHint={!completed && !filled.has(r.id) && r.color === selectedColor}
              wrongSeq={wrongRegion?.id === r.id ? wrongRegion.seq : 0}
              completed={completed}
            />
          ))}
          {!completed &&
            template.regions.map((r) => {
              if (filled.has(r.id)) return null
              if (r.label.r * view.scale < MIN_LABEL_SCREEN_PX) return null
              const fontSize = Math.max(6, Math.min(r.label.r * 1.1, 42))
              return (
                <text
                  key={r.id}
                  x={r.label.x}
                  y={r.label.y}
                  fontSize={fontSize}
                  textAnchor="middle"
                  dominantBaseline="central"
                  fill={r.color === selectedColor ? '#7a6428' : '#a49d90'}
                  fontWeight={r.color === selectedColor ? 700 : 500}
                  pointerEvents="none"
                >
                  {r.color + 1}
                </text>
              )
            })}
        </g>
      </svg>
    </div>
  )
}

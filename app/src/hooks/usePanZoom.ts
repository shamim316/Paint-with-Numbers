import { useCallback, useEffect, useRef, useState } from 'react'

export interface ViewTransform {
  scale: number
  tx: number
  ty: number
}

interface Options {
  contentWidth: number
  contentHeight: number
  /** called when a pointer goes down+up with barely any movement */
  onTap?: (e: PointerEvent) => void
}

const TAP_SLOP_PX = 8

/**
 * Pan/zoom for an SVG viewport: wheel zoom (about the cursor), drag pan,
 * two-finger pinch, and tap detection. Attach the returned ref to the
 * container element and apply `transform` to an inner <g>.
 */
export function usePanZoom({ contentWidth, contentHeight, onTap }: Options) {
  const containerRef = useRef<HTMLDivElement | null>(null)
  const [view, setView] = useState<ViewTransform>({ scale: 1, tx: 0, ty: 0 })
  const [animated, setAnimated] = useState(false)
  const fitScaleRef = useRef(1)
  const animTimer = useRef<ReturnType<typeof setTimeout> | null>(null)

  const viewRef = useRef(view)
  viewRef.current = view
  const onTapRef = useRef(onTap)
  onTapRef.current = onTap

  const clampScale = useCallback(
    (s: number) => Math.min(fitScaleRef.current * 14, Math.max(fitScaleRef.current * 0.7, s)),
    [],
  )

  const fit = useCallback(() => {
    const el = containerRef.current
    if (!el || contentWidth === 0) return
    const { clientWidth: cw, clientHeight: ch } = el
    const scale = Math.min(cw / contentWidth, ch / contentHeight) * 0.97
    fitScaleRef.current = scale
    setView({ scale, tx: (cw - contentWidth * scale) / 2, ty: (ch - contentHeight * scale) / 2 })
  }, [contentWidth, contentHeight])

  useEffect(() => {
    fit()
    const el = containerRef.current
    if (!el) return
    const ro = new ResizeObserver(fit)
    ro.observe(el)
    return () => ro.disconnect()
  }, [fit])

  /** programmatic move (e.g. "find next region"), smoothly animated */
  const focusOn = useCallback(
    (cx: number, cy: number, targetScale: number) => {
      const el = containerRef.current
      if (!el) return
      const scale = clampScale(targetScale)
      setAnimated(true)
      setView({ scale, tx: el.clientWidth / 2 - cx * scale, ty: el.clientHeight / 2 - cy * scale })
      if (animTimer.current) clearTimeout(animTimer.current)
      animTimer.current = setTimeout(() => setAnimated(false), 500)
    },
    [clampScale],
  )

  useEffect(() => {
    const el = containerRef.current
    if (!el) return

    const pointers = new Map<number, { x: number; y: number }>()
    let moved = 0
    let pinchDist = 0

    const onWheel = (e: WheelEvent) => {
      e.preventDefault()
      const v = viewRef.current
      const rect = el.getBoundingClientRect()
      const px = e.clientX - rect.left
      const py = e.clientY - rect.top
      const scale = clampScale(v.scale * Math.exp(-e.deltaY * 0.0018))
      const k = scale / v.scale
      setAnimated(false)
      setView({ scale, tx: px - (px - v.tx) * k, ty: py - (py - v.ty) * k })
    }

    const onDown = (e: PointerEvent) => {
      el.setPointerCapture(e.pointerId)
      pointers.set(e.pointerId, { x: e.clientX, y: e.clientY })
      if (pointers.size === 1) moved = 0
      if (pointers.size === 2) {
        const [a, b] = [...pointers.values()]
        pinchDist = Math.hypot(a.x - b.x, a.y - b.y)
      }
    }

    const onMove = (e: PointerEvent) => {
      const prev = pointers.get(e.pointerId)
      if (!prev) return
      const cur = { x: e.clientX, y: e.clientY }
      pointers.set(e.pointerId, cur)

      if (pointers.size === 1) {
        const dx = cur.x - prev.x
        const dy = cur.y - prev.y
        moved += Math.abs(dx) + Math.abs(dy)
        if (moved > TAP_SLOP_PX) {
          setAnimated(false)
          setView((v) => ({ ...v, tx: v.tx + dx, ty: v.ty + dy }))
        }
      } else if (pointers.size === 2) {
        moved = Infinity // a pinch is never a tap
        const [a, b] = [...pointers.values()]
        const dist = Math.hypot(a.x - b.x, a.y - b.y)
        if (pinchDist > 0) {
          const v = viewRef.current
          const rect = el.getBoundingClientRect()
          const mx = (a.x + b.x) / 2 - rect.left
          const my = (a.y + b.y) / 2 - rect.top
          const scale = clampScale((v.scale * dist) / pinchDist)
          const k = scale / v.scale
          setAnimated(false)
          setView({ scale, tx: mx - (mx - v.tx) * k, ty: my - (my - v.ty) * k })
        }
        pinchDist = dist
      }
    }

    const onUp = (e: PointerEvent) => {
      const wasSingle = pointers.size === 1
      pointers.delete(e.pointerId)
      pinchDist = 0
      if (wasSingle && moved <= TAP_SLOP_PX) onTapRef.current?.(e)
    }

    const onCancel = (e: PointerEvent) => {
      pointers.delete(e.pointerId)
      pinchDist = 0
    }

    el.addEventListener('wheel', onWheel, { passive: false })
    el.addEventListener('pointerdown', onDown)
    el.addEventListener('pointermove', onMove)
    el.addEventListener('pointerup', onUp)
    el.addEventListener('pointercancel', onCancel)
    return () => {
      el.removeEventListener('wheel', onWheel)
      el.removeEventListener('pointerdown', onDown)
      el.removeEventListener('pointermove', onMove)
      el.removeEventListener('pointerup', onUp)
      el.removeEventListener('pointercancel', onCancel)
    }
  }, [clampScale])

  return { containerRef, view, animated, focusOn, fitScale: fitScaleRef }
}

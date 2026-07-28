import type { PuzzleTemplate } from '../types/puzzle'

/** Render the fully-painted artwork to a PNG and trigger a download. */
export async function downloadPaintingPng(template: PuzzleTemplate): Promise<void> {
  const paths = template.regions
    .map((r) => `<path d="${r.path}" fill="${template.palette[r.color]}" stroke="${template.palette[r.color]}" stroke-width="1" fill-rule="evenodd"/>`)
    .join('')
  const svg =
    `<svg xmlns="http://www.w3.org/2000/svg" width="${template.width}" height="${template.height}" ` +
    `viewBox="0 0 ${template.width} ${template.height}">` +
    `<rect width="100%" height="100%" fill="#ffffff"/>${paths}</svg>`

  const blob = new Blob([svg], { type: 'image/svg+xml' })
  const url = URL.createObjectURL(blob)
  try {
    const img = new Image()
    await new Promise<void>((resolve, reject) => {
      img.onload = () => resolve()
      img.onerror = () => reject(new Error('Failed to rasterize painting'))
      img.src = url
    })
    const canvas = document.createElement('canvas')
    canvas.width = template.width
    canvas.height = template.height
    canvas.getContext('2d')!.drawImage(img, 0, 0)
    const pngBlob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, 'image/png'))
    if (!pngBlob) throw new Error('Failed to encode PNG')
    const a = document.createElement('a')
    a.href = URL.createObjectURL(pngBlob)
    a.download = `${template.id}.png`
    a.click()
    URL.revokeObjectURL(a.href)
  } finally {
    URL.revokeObjectURL(url)
  }
}

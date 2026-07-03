// Lazy, cached loaders for the heavy render libraries so they are code-split out
// of the initial bundle and only fetched when a chart/diagram is actually shown.

let mermaidP: Promise<typeof import('mermaid')['default']> | null = null
export async function getMermaid() {
  if (!mermaidP) {
    mermaidP = import('mermaid').then((m) => {
      m.default.initialize({ startOnLoad: false, securityLevel: 'strict' })
      return m.default
    })
  }
  return mermaidP
}

let plotlyP: Promise<any> | null = null
export async function getPlotly(): Promise<any> {
  if (!plotlyP) plotlyP = import('plotly.js-dist-min').then((m: any) => m.default ?? m)
  return plotlyP
}

let uid = 0
export function nextId(prefix = 'm'): string {
  return `${prefix}${++uid}-${Date.now()}`
}

/** Rasterise a rendered SlideCanvas DOM node to a PNG data URL (thumbnails + export). */
export async function captureSlide(el: HTMLElement, scale = 2): Promise<string | null> {
  try {
    const { default: html2canvas } = await import('html2canvas')
    const canvas = await html2canvas(el, { backgroundColor: '#ffffff', scale, logging: false })
    return canvas.toDataURL('image/png')
  } catch {
    return null
  }
}

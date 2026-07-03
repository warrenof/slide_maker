// Lazy, cached loaders for the heavy diagram libraries so they are code-split
// out of the initial bundle (~1.7 MB of mermaid/vega/katex/cytoscape) and only
// fetched when a diagram of that kind is actually shown or exported.

import { api } from '../api'
import type { RenderPayload } from '../types'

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

let vegaP: Promise<typeof import('vega-embed')['default']> | null = null
export async function getVegaEmbed() {
  if (!vegaP) vegaP = import('vega-embed').then((m) => m.default)
  return vegaP
}

let uid = 0
export function nextId(prefix = 'm'): string {
  return `${prefix}${++uid}-${Date.now()}`
}

/** Render a chosen visual to a PNG/SVG data URL for PPTX/HTML export.
 *  Uses the same themed payload the previews use (via /api/render). */
export async function renderToImage(
  type: string,
  spec: string,
  imageData: string,
  ratio: string,
): Promise<{ dataUrl: string; mime: string } | null> {
  const p: RenderPayload = await api.render(type, spec, imageData, ratio)

  if (p.kind === 'image') {
    return { dataUrl: p.payload, mime: 'image/png' }
  }
  if (p.kind === 'mermaid') {
    const mermaid = await getMermaid()
    const { svg } = await mermaid.render(nextId('exp'), p.payload)
    // Rasterise to PNG — PPTX can't embed SVG, and PNG works for HTML too.
    const png = await svgStringToPng(svg)
    return { dataUrl: png ?? svgToDataUrl(svg), mime: png ? 'image/png' : 'image/svg+xml' }
  }
  if (p.kind === 'vega') {
    const embed = await getVegaEmbed()
    const holder = document.createElement('div')
    holder.style.position = 'fixed'
    holder.style.left = '-99999px'
    document.body.appendChild(holder)
    try {
      const result = await embed(holder, p.payload, { actions: false, renderer: 'svg' })
      const url = await result.view.toImageURL('png', 2)
      return { dataUrl: url, mime: 'image/png' }
    } finally {
      holder.remove()
    }
  }
  if (p.kind === 'html') {
    const holder = document.createElement('div')
    holder.style.position = 'fixed'
    holder.style.left = '-99999px'
    holder.style.width = '960px'
    holder.innerHTML = p.payload
    document.body.appendChild(holder)
    try {
      const { default: html2canvas } = await import('html2canvas')
      const canvas = await html2canvas(holder, { backgroundColor: '#ffffff', scale: 2 })
      return { dataUrl: canvas.toDataURL('image/png'), mime: 'image/png' }
    } finally {
      holder.remove()
    }
  }
  return null
}

function svgToDataUrl(svg: string): string {
  return 'data:image/svg+xml;base64,' + btoa(unescape(encodeURIComponent(svg)))
}

/** Rasterise an SVG string to a PNG data URL, or null on failure. */
async function svgStringToPng(svg: string, scale = 2): Promise<string | null> {
  try {
    // Measure via a detached DOM node (mermaid SVGs may omit width/height).
    const holder = document.createElement('div')
    holder.style.cssText = 'position:fixed;left:-99999px;top:0'
    holder.innerHTML = svg
    document.body.appendChild(holder)
    const el = holder.querySelector('svg') as SVGSVGElement
    const rect = el.getBoundingClientRect()
    const w = Math.max(1, Math.round(rect.width)) || 800
    const h = Math.max(1, Math.round(rect.height)) || 600
    holder.remove()

    const img = new Image()
    await new Promise<void>((resolve, reject) => {
      img.onload = () => resolve()
      img.onerror = reject
      img.src = svgToDataUrl(svg)
    })
    const canvas = document.createElement('canvas')
    canvas.width = w * scale
    canvas.height = h * scale
    const ctx = canvas.getContext('2d')
    if (!ctx) return null
    ctx.fillStyle = '#ffffff'
    ctx.fillRect(0, 0, canvas.width, canvas.height)
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
    return canvas.toDataURL('image/png')
  } catch {
    return null
  }
}

import axios from 'axios'
import type {
  Slide, SlideOption, SlideBrief, Settings, Usage, RenderPayload, StructuredSlide,
} from './types'

const http = axios.create({ baseURL: '/api' })

// Every LLM route echoes the refreshed usage tally; a single callback lets the
// store fold it in without each caller wiring it up.
let onUsage: (u: Usage) => void = () => {}
export function registerUsageSink(fn: (u: Usage) => void) {
  onUsage = fn
}
function absorb<T extends { usage?: Usage }>(data: T): T {
  if (data && data.usage) onUsage(data.usage)
  return data
}

export function errorMessage(e: any): string {
  return e?.response?.data?.detail || e?.message || String(e)
}

export interface ModelsResponse {
  chat_models: string[]
  image_models: string[]
  count: number
  defaults: { split: string; review: string; options: string; image: string }
}

export interface ProjectInfo {
  file: string
  project_name: string
  slides: number
  mtime: number
}

export const api = {
  async keyStatus(): Promise<boolean> {
    return (await http.get('/key-status')).data.present
  },
  async models(): Promise<ModelsResponse> {
    return (await http.get('/models')).data
  },
  async usage(): Promise<Usage> {
    return (await http.get('/usage')).data
  },
  async resetUsage(): Promise<Usage> {
    return (await http.post('/usage/reset')).data
  },

  async walkthrough(): Promise<{ slides: Slide[]; error: string }> {
    return (await http.get('/walkthrough')).data
  },
  async parse(file: File, s: Settings, splitModel: string): Promise<{ slides: Slide[]; error: string }> {
    const form = new FormData()
    form.append('file', file)
    form.append('context', s.context)
    form.append('target', s.target)
    form.append('content_mode', s.content_mode)
    form.append('format_mode', s.format_mode)
    form.append('split_model', splitModel)
    return absorb((await http.post('/parse', form)).data)
  },

  async rewrite(slides: Slide[], settings: Settings, model: string): Promise<{ slides: any[] }> {
    return absorb((await http.post('/rewrite', { slides, settings, model })).data)
  },

  // Phase 2 — restructure the deck into an IA framework.
  async structure(slides: Slide[], settings: Settings, framework: string, model: string): Promise<{ slides: StructuredSlide[] }> {
    return absorb((await http.post('/structure', { slides, settings, framework, model })).data)
  },

  // Phase 3 — one composed option; refine adds another; reformat condenses to fit.
  async option(slide: Slide, settings: Settings, model: string, framework: string, ratio: string): Promise<{ option: SlideOption }> {
    return absorb((await http.post('/options', { slide, settings, model, framework, ratio })).data)
  },
  async refineOption(slide: Slide, settings: Settings, model: string, existing_labels: string[], steer: string, framework: string, ratio: string): Promise<{ option: SlideOption }> {
    return absorb((await http.post('/refine-option', { slide, settings, model, existing_labels, steer, framework, ratio })).data)
  },
  async reformatOption(slide: Slide, option: SlideOption, settings: Settings, model: string, ratio: string): Promise<{ option: SlideOption }> {
    return absorb((await http.post('/reformat-option', { slide, option, settings, model, ratio })).data)
  },
  async image(prompt: string, model: string): Promise<{ image_data: string }> {
    return absorb((await http.post('/image', { prompt, model })).data)
  },

  async render(kind: string, spec: string, imageData: string, ratio: string): Promise<RenderPayload> {
    return (await http.post('/render', { kind, spec, image_data: imageData, ratio })).data
  },

  async compile(briefs: SlideBrief[], settings: Settings): Promise<{ markdown: string; filename: string }> {
    return (await http.post('/compile', { briefs, settings })).data
  },
  async exportDeck(
    fmt: 'pptx' | 'html' | 'json',
    briefs: SlideBrief[],
    settings: Settings,
    images: Record<number, string>,
  ): Promise<{ blob: Blob; filename: string }> {
    if (fmt === 'json') {
      const r = (await http.post('/export/json', { briefs, settings, images })).data
      return { blob: new Blob([JSON.stringify(r.data, null, 2)], { type: 'application/json' }), filename: r.filename }
    }
    const r = await http.post(`/export/${fmt}`, { briefs, settings, images }, { responseType: 'blob' })
    const cd = (r.headers['content-disposition'] as string) || ''
    const m = /filename="?([^"]+)"?/.exec(cd)
    return { blob: r.data as Blob, filename: m ? m[1] : `deck.${fmt}` }
  },

  async autosaveWrite(snapshot: any, projectName: string): Promise<{ path: string }> {
    return (await http.post('/autosave', { snapshot, project_name: projectName })).data
  },
  async autosaveRead(projectName: string): Promise<any | null> {
    return (await http.get('/autosave', { params: { project_name: projectName } })).data.snapshot
  },
  async listProjects(): Promise<ProjectInfo[]> {
    return (await http.get('/projects')).data.projects
  },
  async deleteProject(projectName: string): Promise<boolean> {
    return (await http.delete('/autosave', { params: { project_name: projectName } })).data.deleted
  },
}

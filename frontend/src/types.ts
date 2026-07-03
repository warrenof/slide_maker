// Wire types mirroring the Python dataclasses in src/models.py.

export interface Slide {
  index: number
  title: string
  content: string
  notes: string
  source_format: string
}

export interface DiagramOption {
  type: string // graph | chart | diagram | cartoon | layout | combo
  label: string
  description: string
  spec: string
  image_prompt: string
}

export interface SlideBrief {
  slide: Slide
  options: DiagramOption[]
  selected_index: number | null
  refined_description: string
  image_data: string
  options_model: string
  image_model: string
}

export interface Settings {
  project_name: string
  context: string
  target: string
  content_mode: string
  format_mode: string
  aspect_ratio: string
  review_model: string
  options_model: string
  image_model: string
}

export interface ReviewItem {
  index: number
  issue: string
  suggestion: string
  priority: string // high | medium | low
  split?: boolean
}

export interface Review {
  overall_feedback: string
  audience_fit_score: number | null
  per_slide: ReviewItem[]
}

export interface Usage {
  calls: number
  prompt_tokens: number
  completion_tokens: number
  total_tokens: number
  cost: number
}

export interface RenderPayload {
  kind: 'mermaid' | 'vega' | 'html' | 'image' | 'empty' | 'error'
  payload: any
}

export const OPTION_TYPES = ['graph', 'chart', 'diagram', 'cartoon', 'layout', 'combo']

export function optionLabel(o: DiagramOption): string {
  const t = o.type ? o.type[0].toUpperCase() + o.type.slice(1) : ''
  return `${t} — ${o.label}`
}

export function emptySlide(partial: Partial<Slide> = {}): Slide {
  return { index: 0, title: '', content: '', notes: '', source_format: '', ...partial }
}

// Wire types mirroring the composed-slide model in src/models.py.

export interface SlideElement {
  kind: string // assertion | paragraph | bullets | metric | quote | chart | diagram | image
  text?: string
  items?: string[]
  value?: string
  label?: string
  attribution?: string
  spec?: string
  image_prompt?: string
  image_data?: string
}

export interface SlideOption {
  layout: string
  label: string
  description: string
  rationale: string
  elements: SlideElement[]
}

export interface Slide {
  index: number
  title: string
  content: string
  notes: string
  source_format: string
  assertion: string
  key_points: string[]
}

export interface SlideBrief {
  slide: Slide
  options: SlideOption[]
  selected_index: number | null
  refined_description: string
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

export interface StructuredSlide {
  index: number
  title: string
  assertion: string
  key_points: string[]
  content: string
}

export interface Usage {
  calls: number
  prompt_tokens: number
  completion_tokens: number
  total_tokens: number
  cost: number
}

export interface RenderPayload {
  kind: 'plotly' | 'mermaid' | 'image' | 'empty' | 'error'
  payload: any
}

export const ELEMENT_KINDS = [
  'assertion', 'paragraph', 'bullets', 'metric', 'quote', 'chart', 'diagram', 'image',
]

export const VISUAL_KINDS = ['chart', 'diagram', 'image']

export const LAYOUTS = [
  'assertion-evidence', 'two-column', 'comparison',
  'single-visual', 'big-number', 'timeline', 'grid',
]

export const FRAMEWORKS = ['Minto Pyramid', 'Assertion-Evidence', 'Progressive Disclosure']

export function optionLabel(o: SlideOption): string {
  return o.label ? `${o.layout} — ${o.label}` : o.layout
}

export function emptySlide(partial: Partial<Slide> = {}): Slide {
  return {
    index: 0, title: '', content: '', notes: '', source_format: '',
    assertion: '', key_points: [], ...partial,
  }
}

export function emptyElement(kind = 'paragraph'): SlideElement {
  return { kind, text: '', items: [], value: '', label: '', attribution: '', spec: '', image_prompt: '', image_data: '' }
}

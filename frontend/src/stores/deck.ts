import { defineStore } from 'pinia'
import { ref, reactive, computed, watch } from 'vue'
import { api, registerUsageSink, errorMessage, type ModelsResponse, type ProjectInfo } from '../api'
import {
  emptySlide, optionLabel,
  type Slide, type SlideOption, type SlideElement, type SlideBrief,
  type Settings, type Usage,
} from '../types'

const DEFAULT_SETTINGS: Settings = {
  project_name: '', context: '', target: 'generalists',
  content_mode: 'keep', format_mode: 'Quick Read', aspect_ratio: '16:9',
  review_model: '', options_model: '', image_model: '',
}

function contentSig(slides: { title: string; content: string }[]): string {
  return slides.map((s) => `${s.title}::${s.content}`).join('||')
}

// Client-side v1→v2 option migration (mirrors src/models._migrate_v1_option).
function migrateOption(o: any): SlideOption {
  if (o && Array.isArray(o.elements)) {
    return {
      layout: o.layout || 'single-visual', label: o.label || '',
      description: o.description || '', rationale: o.rationale || '',
      elements: o.elements.map((e: any) => ({ kind: e.kind || 'paragraph', ...e })),
    }
  }
  const map: Record<string, string> = { graph: 'diagram', diagram: 'diagram', chart: 'chart', cartoon: 'image', layout: 'diagram', combo: 'diagram' }
  const kind = map[(o?.type || 'graph').toLowerCase()] || 'diagram'
  const el: SlideElement = { kind, spec: kind === 'image' ? '' : (o?.spec || ''), image_prompt: kind === 'image' ? (o?.image_prompt || '') : '', image_data: kind === 'image' ? (o?.image_data || '') : '' }
  return { layout: 'single-visual', label: o?.label || '', description: o?.description || '', rationale: '', elements: [el] }
}

export const useDeck = defineStore('deck', () => {
  // ── catalogue / environment ──────────────────────────────────────────────
  const keyPresent = ref(false)
  const chatModels = ref<string[]>([])
  const imageModels = ref<string[]>([])
  const modelsCount = ref(0)
  const defaults = ref<ModelsResponse['defaults']>({ split: '', review: '', options: '', image: '' })

  // ── settings ─────────────────────────────────────────────────────────────
  const settings = reactive<Settings>({ ...DEFAULT_SETTINGS })
  const applied = reactive<Settings>({ ...DEFAULT_SETTINGS })
  const settingsApplied = ref(false)
  const dirty = computed(() => JSON.stringify(settings) !== JSON.stringify(applied))

  // ── navigation ───────────────────────────────────────────────────────────
  const activeTab = ref<'parse' | 'structure' | 'design'>('parse')
  const drawerOpen = ref(false)
  function setTab(t: 'parse' | 'structure' | 'design') { activeTab.value = t }

  // ── pipeline state ───────────────────────────────────────────────────────
  const slides = ref<Slide[]>([])
  const seedSig = ref<string | null>(null)
  const parseError = ref('')
  const confirmed = ref<Slide[]>([])

  const rewriteSlides = ref<Record<number, { title: string; content: string }>>({})
  const rewriteAccepts = ref<boolean[]>([])
  const rewriteError = ref('')
  const rewriteDone = ref(false)

  const framework = ref('Assertion-Evidence')
  const structured = ref<Slide[]>([])

  const briefs = ref<SlideBrief[]>([])
  const lastGen = ref<number | null>(null)
  const overflow = ref<Record<number, number>>({})
  function setOverflow(i: number, pct: number) { overflow.value = { ...overflow.value, [i]: pct } }

  const usage = ref<Usage>({ calls: 0, prompt_tokens: 0, completion_tokens: 0, total_tokens: 0, cost: 0 })

  // ── async op tracking ────────────────────────────────────────────────────
  const inFlight = ref<Set<string>>(new Set())
  const busyLabel = ref('')
  const busy = computed(() => inFlight.value.size > 0)
  function isBusy(key: string): boolean { return inFlight.value.has(key) }

  let errorSink: (msg: string) => void = (m) => console.error(m)
  function registerErrorSink(fn: (msg: string) => void) { errorSink = fn }

  async function run<T>(key: string, label: string, fn: () => Promise<T>): Promise<T | undefined> {
    const next = new Set(inFlight.value); next.add(key); inFlight.value = next
    busyLabel.value = label
    try { return await fn() } catch (e) { errorSink(errorMessage(e)); return undefined } finally {
      const done = new Set(inFlight.value); done.delete(key); inFlight.value = done
    }
  }

  registerUsageSink((u) => { usage.value = u })

  // ── derived ──────────────────────────────────────────────────────────────
  const rewriteActive = computed(() => applied.content_mode !== 'keep' && confirmed.value.length > 0)
  const effectiveSlides = computed<Slide[]>(() => {
    if (applied.content_mode === 'keep' || !rewriteDone.value) return [...confirmed.value]
    return confirmed.value.map((s, i) => {
      const rw = rewriteSlides.value[i]
      return rewriteAccepts.value[i] && rw ? { ...s, title: rw.title, content: rw.content } : s
    })
  })
  const generatedCount = computed(() => briefs.value.filter((b) => b.options.length).length)
  const readyToExport = computed(() => briefs.value.length > 0 && briefs.value.every((b) => b.selected_index != null))

  // ── init / settings ──────────────────────────────────────────────────────
  async function init() {
    try {
      keyPresent.value = await api.keyStatus()
      const m = await api.models()
      chatModels.value = m.chat_models; imageModels.value = m.image_models
      modelsCount.value = m.count; defaults.value = m.defaults
      if (!settings.review_model) settings.review_model = m.defaults.review
      if (!settings.options_model) settings.options_model = m.defaults.options
      if (!settings.image_model) settings.image_model = m.defaults.image
      Object.assign(applied, JSON.parse(JSON.stringify(settings)))
    } catch (e) { console.error('init failed', e) }
    try {
      const snap = await api.autosaveRead('')
      if (snap && ((snap.slides || []).length || (snap.briefs || []).length)) pendingResume.value = snap
    } catch { /* none */ }
  }

  const pendingResume = ref<any>(null)
  const resumeAvailable = computed(() => !!pendingResume.value)
  function acceptResume() { if (pendingResume.value) { hydrate(pendingResume.value); pendingResume.value = null } }
  function dismissResume() { pendingResume.value = null }

  function applySettings() {
    Object.assign(applied, JSON.parse(JSON.stringify(settings)))
    settingsApplied.value = true
  }

  function clearAll() {
    Object.assign(settings, { ...DEFAULT_SETTINGS })
    settings.review_model = defaults.value.review
    settings.options_model = defaults.value.options
    settings.image_model = defaults.value.image
    Object.assign(applied, JSON.parse(JSON.stringify(settings)))
    settingsApplied.value = false
    slides.value = []; seedSig.value = null; parseError.value = ''
    confirmed.value = []; rewriteSlides.value = {}; rewriteAccepts.value = []
    rewriteError.value = ''; rewriteDone.value = false
    structured.value = []; briefs.value = []; lastGen.value = null; overflow.value = {}
    activeTab.value = 'parse'
    usage.value = { calls: 0, prompt_tokens: 0, completion_tokens: 0, total_tokens: 0, cost: 0 }
    api.resetUsage().catch(() => {})
  }

  // ── Phase 1 — parse & edit ───────────────────────────────────────────────
  function seedSlides(newSlides: Slide[]) {
    const sig = contentSig(newSlides)
    if (sig === seedSig.value) return
    seedSig.value = sig
    slides.value = newSlides.map((s, i) => ({ ...emptySlide(), ...s, index: i }))
  }
  async function parseFile(file: File) {
    parseError.value = ''
    await run('parse', 'Parsing deck…', async () => {
      const res = await api.parse(file, applied, defaults.value.split)
      if (res.error) { parseError.value = res.error; return }
      seedSlides(res.slides)
    })
  }
  async function loadWalkthrough() {
    parseError.value = ''
    await run('parse', 'Loading walkthrough…', async () => {
      const res = await api.walkthrough()
      if (res.error) { parseError.value = res.error; return }
      seedSlides(res.slides)
    })
  }
  function addSlide() { slides.value.push(emptySlide({ title: 'New slide', source_format: 'manual', index: slides.value.length })) }
  function deleteSlide(i: number) { slides.value.splice(i, 1); reindexSlides() }
  function moveSlide(i: number, dir: -1 | 1) {
    const j = i + dir
    if (j < 0 || j >= slides.value.length) return
    const a = slides.value;[a[i], a[j]] = [a[j], a[i]]; reindexSlides()
  }
  function reindexSlides() { slides.value.forEach((s, i) => (s.index = i)) }
  function confirmSlides() {
    confirmed.value = slides.value.map((s, i) => ({ ...s, index: i }))
    rewriteDone.value = false; rewriteSlides.value = {}
    structured.value = []; briefs.value = []
    if (rewriteActive.value) runRewrite()
    activeTab.value = 'structure'
  }

  async function runRewrite() {
    rewriteError.value = ''; rewriteDone.value = false
    await run('rewrite', `Applying '${applied.content_mode}' rewrite…`, async () => {
      const res = await api.rewrite(confirmed.value, applied, applied.review_model)
      const map: Record<number, { title: string; content: string }> = {}
      ;(res.slides || []).forEach((it: any, i: number) => { map[it.index ?? i] = { title: it.title ?? '', content: it.content ?? '' } })
      rewriteSlides.value = map
      rewriteAccepts.value = confirmed.value.map(() => true)
      rewriteDone.value = true
    })
  }

  // ── Phase 2 — IA structuring ─────────────────────────────────────────────
  async function structureDeck() {
    await run('structure', `Structuring with ${framework.value}…`, async () => {
      const res = await api.structure(effectiveSlides.value, applied, framework.value, applied.review_model)
      structured.value = (res.slides || []).map((s, i) => emptySlide({
        index: i, title: s.title, content: s.content, source_format: 'structured',
        assertion: s.assertion, key_points: s.key_points || [],
      }))
      seedBriefs()
      activeTab.value = 'design'
    })
  }

  // ── Phase 3 — composed options ───────────────────────────────────────────
  function seedBriefs() {
    briefs.value = structured.value.map((s) => ({
      slide: { ...s }, options: [], selected_index: null,
      refined_description: '', options_model: '', image_model: '',
    }))
    lastGen.value = null; overflow.value = {}
  }
  function optionModelFor(i: number) { return briefs.value[i].options_model || applied.options_model }
  function imageModelFor(i: number) { return briefs.value[i].image_model || applied.image_model }

  async function generateOption(i: number) {
    await run(`options:${i}`, `Composing slide ${i + 1}…`, async () => {
      const res = await api.option(briefs.value[i].slide, applied, optionModelFor(i), framework.value, applied.aspect_ratio)
      briefs.value[i].options = [res.option]
      briefs.value[i].selected_index = 0
      lastGen.value = i
    })
  }
  async function refineOption(i: number, steer: string) {
    await run(`options:${i}`, `Refining slide ${i + 1}…`, async () => {
      const labels = briefs.value[i].options.map(optionLabel)
      const res = await api.refineOption(briefs.value[i].slide, applied, optionModelFor(i), labels, steer, framework.value, applied.aspect_ratio)
      briefs.value[i].options.push(res.option)
      briefs.value[i].selected_index = briefs.value[i].options.length - 1
      lastGen.value = i
    })
  }
  async function reformatOption(i: number) {
    const sel = briefs.value[i].selected_index ?? 0
    const opt = briefs.value[i].options[sel]
    if (!opt) return
    await run(`reformat:${i}`, `Reformatting slide ${i + 1} to fit…`, async () => {
      const res = await api.reformatOption(briefs.value[i].slide, opt, applied, optionModelFor(i), applied.aspect_ratio)
      briefs.value[i].options[sel] = res.option
    })
  }
  async function generateImage(i: number, elIdx: number, prompt: string) {
    await run(`image:${i}:${elIdx}`, `Generating image for slide ${i + 1}…`, async () => {
      const res = await api.image(prompt, imageModelFor(i))
      const sel = briefs.value[i].selected_index ?? 0
      if (briefs.value[i].options[sel]?.elements[elIdx]) briefs.value[i].options[sel].elements[elIdx].image_data = res.image_data
    })
  }
  function selectOption(i: number, idx: number) { briefs.value[i].selected_index = idx }

  async function generateAll(concurrency = 3) {
    const todo = briefs.value.map((_, i) => i).filter((i) => !briefs.value[i].options.length)
    let cursor = 0
    const worker = async () => { while (cursor < todo.length) await generateOption(todo[cursor++]) }
    await Promise.all(Array.from({ length: Math.min(concurrency, todo.length) }, worker))
  }

  // ── Phase 4 — compile / export ───────────────────────────────────────────
  async function compile() { return api.compile(briefs.value, applied) }
  async function exportDeck(fmt: 'pptx' | 'html' | 'json', images: Record<number, string>) {
    return run(`export:${fmt}`, `Exporting ${fmt.toUpperCase()}…`, async () => api.exportDeck(fmt, briefs.value, applied, images))
  }

  // ── Save / Load / Autosave / Undo / Projects ─────────────────────────────
  function snapshot() {
    return {
      version: 2,
      settings: {
        project_name: applied.project_name, context: applied.context, target: applied.target,
        content_mode: applied.content_mode, format_mode: applied.format_mode,
        aspect_ratio: applied.aspect_ratio, framework: framework.value,
      },
      slides: briefs.value.length ? briefs.value.map((b) => b.slide) : slides.value,
      briefs: briefs.value.map((b) => JSON.parse(JSON.stringify(b))),
    }
  }
  function hydrate(snap: any) {
    if (!snap) return
    const s = snap.settings || {}
    Object.assign(settings, {
      project_name: s.project_name ?? '', context: s.context ?? '', target: s.target ?? settings.target,
      content_mode: s.content_mode ?? settings.content_mode, format_mode: s.format_mode ?? settings.format_mode,
      aspect_ratio: s.aspect_ratio ?? settings.aspect_ratio,
    })
    if (s.framework) framework.value = s.framework
    Object.assign(applied, JSON.parse(JSON.stringify(settings)))
    briefs.value = (snap.briefs || []).map((b: any) => ({
      slide: { ...emptySlide(), ...b.slide },
      options: (b.options || []).map(migrateOption),
      selected_index: b.selected_index ?? null,
      refined_description: b.refined_description ?? '',
      options_model: b.options_model ?? '', image_model: b.image_model ?? '',
    }))
    slides.value = (snap.slides || []).map((sl: any, i: number) => ({ ...emptySlide(), ...sl, index: i }))
    if (briefs.value.length) { structured.value = briefs.value.map((b) => ({ ...b.slide })); activeTab.value = 'design' }
    seedSig.value = contentSig(slides.value)
  }
  async function restoreAutosave(): Promise<boolean> {
    const snap = await api.autosaveRead(applied.project_name)
    if (!snap) return false
    hydrate(snap); return true
  }

  const undoStack: string[] = []; const redoStack: string[] = []
  const canUndo = ref(false); const canRedo = ref(false)
  function _flags() { canUndo.value = undoStack.length > 1; canRedo.value = redoStack.length > 0 }
  function pushHistory() {
    const snap = JSON.stringify(snapshot())
    if (undoStack.length && undoStack[undoStack.length - 1] === snap) return
    undoStack.push(snap); if (undoStack.length > 50) undoStack.shift()
    redoStack.length = 0; _flags()
  }
  function undo() { if (undoStack.length < 2) return; redoStack.push(undoStack.pop() as string); hydrate(JSON.parse(undoStack[undoStack.length - 1])); _flags() }
  function redo() { const s = redoStack.pop(); if (!s) return; undoStack.push(s); hydrate(JSON.parse(s)); _flags() }

  const projects = ref<ProjectInfo[]>([])
  async function refreshProjects() { projects.value = await api.listProjects().catch(() => []) }
  async function loadProject(name: string) { const snap = await api.autosaveRead(name); if (snap) hydrate(snap) }
  async function deleteProject(name: string) { await api.deleteProject(name).catch(() => false); await refreshProjects() }

  let autosaveTimer: number | undefined; let historyTimer: number | undefined
  watch(() => [slides.value, briefs.value, applied, framework.value] as const, () => {
    clearTimeout(historyTimer); historyTimer = window.setTimeout(pushHistory, 600)
    if (!slides.value.length && !briefs.value.length) return
    clearTimeout(autosaveTimer)
    autosaveTimer = window.setTimeout(() => { api.autosaveWrite(snapshot(), applied.project_name).catch(() => {}) }, 1200)
  }, { deep: true })

  return {
    keyPresent, chatModels, imageModels, modelsCount, defaults,
    settings, applied, settingsApplied, dirty,
    activeTab, drawerOpen, setTab,
    slides, parseError, confirmed,
    rewriteSlides, rewriteAccepts, rewriteError, rewriteDone, rewriteActive,
    framework, structured, briefs, lastGen, overflow, setOverflow,
    usage, busy, busyLabel, isBusy, registerErrorSink,
    effectiveSlides, generatedCount, readyToExport,
    resumeAvailable, acceptResume, dismissResume,
    canUndo, canRedo, undo, redo, projects, refreshProjects, loadProject, deleteProject,
    init, applySettings, clearAll,
    parseFile, loadWalkthrough, addSlide, deleteSlide, moveSlide, reindexSlides, confirmSlides,
    runRewrite, structureDeck,
    generateOption, refineOption, reformatOption, generateImage, selectOption, generateAll,
    optionModelFor, imageModelFor,
    compile, exportDeck, snapshot, hydrate, restoreAutosave,
  }
})

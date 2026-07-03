import { defineStore } from 'pinia'
import { ref, reactive, computed, watch } from 'vue'
import { api, registerUsageSink, errorMessage, type ModelsResponse, type ProjectInfo } from '../api'
import { renderToImage } from '../composables/useRenderer'
import {
  emptySlide,
  type Slide, type SlideBrief, type Settings, type Review, type Usage, type DiagramOption,
} from '../types'

const DEFAULT_SETTINGS: Settings = {
  project_name: '', context: '', target: 'generalists',
  content_mode: 'keep', format_mode: 'Quick Read', aspect_ratio: '16:9',
  review_model: '', options_model: '', image_model: '',
}

function contentSig(slides: { title: string; content: string }[]): string {
  return slides.map((s) => `${s.title}::${s.content}`).join('||')
}

export const useDeck = defineStore('deck', () => {
  // ── catalogue / environment ──────────────────────────────────────────────
  const keyPresent = ref(false)
  const chatModels = ref<string[]>([])
  const imageModels = ref<string[]>([])
  const modelsCount = ref(0)
  const defaults = ref<ModelsResponse['defaults']>({ split: '', review: '', options: '', image: '' })

  // ── settings (live form vs applied) ──────────────────────────────────────
  const settings = reactive<Settings>({ ...DEFAULT_SETTINGS })
  const applied = reactive<Settings>({ ...DEFAULT_SETTINGS })
  const settingsApplied = ref(false)
  const dirty = computed(() => JSON.stringify(settings) !== JSON.stringify(applied))

  // ── pipeline state ───────────────────────────────────────────────────────
  const slides = ref<Slide[]>([]) // Phase 1 working list
  const seedSig = ref<string | null>(null)
  const parseError = ref('')

  const confirmed = ref<Slide[]>([])

  const rewriteSlides = ref<Record<number, { title: string; content: string }>>({})
  const rewriteAccepts = ref<boolean[]>([])
  const rewriteError = ref('')
  const rewriteDone = ref(false)

  const review = ref<Review | null>(null)
  const reviewError = ref('')
  const reviewAccepts = ref<boolean[]>([])
  const reviewSplits = ref<boolean[]>([])

  const reviewed = ref<Slide[]>([])
  const briefs = ref<SlideBrief[]>([])
  const lastGen = ref<number | null>(null)

  const usage = ref<Usage>({ calls: 0, prompt_tokens: 0, completion_tokens: 0, total_tokens: 0, cost: 0 })

  // ── async op tracking (per-operation, enables concurrency + spinners) ──────
  const inFlight = ref<Set<string>>(new Set())
  const busyLabel = ref('')
  const busy = computed(() => inFlight.value.size > 0)
  function isBusy(key: string): boolean { return inFlight.value.has(key) }

  // Errors are surfaced through a sink (App.vue wires it to a PrimeVue toast),
  // mirroring registerUsageSink — the store lives outside a component setup so
  // it can't call useToast() directly.
  let errorSink: (msg: string) => void = (m) => console.error(m)
  function registerErrorSink(fn: (msg: string) => void) { errorSink = fn }

  /** Run an async op under a tracked key: spinner on, errors → toast, always cleared. */
  async function run<T>(key: string, label: string, fn: () => Promise<T>): Promise<T | undefined> {
    const next = new Set(inFlight.value); next.add(key); inFlight.value = next
    busyLabel.value = label
    try {
      return await fn()
    } catch (e) {
      errorSink(errorMessage(e))
      return undefined
    } finally {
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
      if (rewriteAccepts.value[i] && rw) return { ...s, title: rw.title, content: rw.content }
      return s
    })
  })

  // ── init ─────────────────────────────────────────────────────────────────
  async function init() {
    try {
      keyPresent.value = await api.keyStatus()
      const m = await api.models()
      chatModels.value = m.chat_models
      imageModels.value = m.image_models
      modelsCount.value = m.count
      defaults.value = m.defaults
      // Seed model dropdowns with the server defaults.
      if (!settings.review_model) settings.review_model = m.defaults.review
      if (!settings.options_model) settings.options_model = m.defaults.options
      if (!settings.image_model) settings.image_model = m.defaults.image
      Object.assign(applied, JSON.parse(JSON.stringify(settings)))
    } catch (e) {
      // Offline / API down — leave defaults; components still render.
      console.error('init failed', e)
    }
    // Offer to resume the last (default-project) autosave, if any real work exists.
    try {
      const snap = await api.autosaveRead('')
      if (snap && ((snap.slides || []).length || (snap.briefs || []).length)) {
        pendingResume.value = snap
      }
    } catch { /* no autosave */ }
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
    slides.value = []
    seedSig.value = null
    parseError.value = ''
    confirmed.value = []
    rewriteSlides.value = {}
    rewriteAccepts.value = []
    rewriteError.value = ''
    rewriteDone.value = false
    review.value = null
    reviewError.value = ''
    reviewAccepts.value = []
    reviewSplits.value = []
    reviewed.value = []
    briefs.value = []
    lastGen.value = null
    // Reset the running token/cost tally for the new deck.
    usage.value = { calls: 0, prompt_tokens: 0, completion_tokens: 0, total_tokens: 0, cost: 0 }
    api.resetUsage().catch(() => {})
  }

  // ── Phase 1 — parse & edit ───────────────────────────────────────────────
  function seedSlides(newSlides: Slide[]) {
    // Only re-seed when the parsed content actually changed, so re-parsing
    // (e.g. after a settings tweak) never clobbers manual edits.
    const sig = contentSig(newSlides)
    if (sig === seedSig.value) return
    seedSig.value = sig
    slides.value = newSlides.map((s, i) => ({ ...s, index: i }))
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

  function addSlide() {
    slides.value.push(emptySlide({ title: 'New slide', source_format: 'manual', index: slides.value.length }))
  }
  function deleteSlide(i: number) { slides.value.splice(i, 1); reindexWorking() }
  function moveSlide(i: number, dir: -1 | 1) {
    const j = i + dir
    if (j < 0 || j >= slides.value.length) return
    const arr = slides.value
    ;[arr[i], arr[j]] = [arr[j], arr[i]]
    reindexWorking()
  }
  function reindexWorking() { slides.value.forEach((s, i) => (s.index = i)) }

  function confirmSlides() {
    confirmed.value = slides.value.map((s, i) => ({ ...s, index: i }))
    rewriteDone.value = false
    rewriteSlides.value = {}
    review.value = null
    reviewed.value = []
    briefs.value = []
    if (rewriteActive.value) runRewrite()
  }

  // ── Phase 1.5 — rewrite ──────────────────────────────────────────────────
  async function runRewrite() {
    rewriteError.value = ''
    rewriteDone.value = false
    await run('rewrite', `Applying '${applied.content_mode}' rewrite…`, async () => {
      const res = await api.rewrite(confirmed.value, applied, applied.review_model)
      const map: Record<number, { title: string; content: string }> = {}
      ;(res.slides || []).forEach((it: any, i: number) => {
        map[it.index ?? i] = { title: it.title ?? '', content: it.content ?? '' }
      })
      rewriteSlides.value = map
      rewriteAccepts.value = confirmed.value.map(() => true)
      rewriteDone.value = true
    })
  }

  // ── Phase 2 — review ─────────────────────────────────────────────────────
  async function runReview() {
    reviewError.value = ''
    review.value = null
    await run('review', 'Reviewing deck flow…', async () => {
      const res = await api.review(effectiveSlides.value, applied, applied.review_model)
      review.value = res
      reviewAccepts.value = (res.per_slide || []).map(() => false)
      reviewSplits.value = (res.per_slide || []).map(() => false)
    })
  }

  function isSplittable(item: { split?: boolean; suggestion?: string }): boolean {
    return !!item.split || (item.suggestion || '').toLowerCase().includes('split')
  }

  async function proceedToEnrich() {
    await run('proceed', 'Applying review…', async () => {
      const work: Slide[] = effectiveSlides.value.map((s) => ({ ...s }))
      const per = review.value?.per_slide || []
      // Append accepted suggestions as notes (by original slide index).
      per.forEach((item, i) => {
        if (reviewAccepts.value[i] && item.index >= 0 && item.index < work.length) {
          const note = `[Review suggestion] ${item.suggestion || ''}`
          work[item.index].notes = work[item.index].notes ? `${work[item.index].notes}\n${note}` : note
        }
      })
      const splitIdx = new Set<number>()
      per.forEach((item, i) => { if (reviewSplits.value[i]) splitIdx.add(item.index) })

      const out: Slide[] = []
      for (const s of work) {
        if (splitIdx.has(s.index)) {
          try {
            const res = await api.splitSlide(s, applied, applied.review_model)
            const parts = (res.slides || []).slice(0, 2)
            if (parts.length === 2) {
              out.push({ ...s, title: parts[0].title ?? s.title, content: parts[0].content ?? s.content })
              out.push(emptySlide({ title: parts[1].title ?? `${s.title} (cont.)`, content: parts[1].content ?? '', source_format: s.source_format }))
              continue
            }
          } catch { /* split failed → keep the original slide */ }
        }
        out.push(s)
      }
      out.forEach((s, i) => (s.index = i))
      reviewed.value = out
      seedBriefs()
    })
  }

  // ── Phase 3 — enrich ─────────────────────────────────────────────────────
  function seedBriefs() {
    briefs.value = reviewed.value.map((s) => ({
      slide: { ...s },
      options: [],
      selected_index: null,
      refined_description: '',
      image_data: '',
      options_model: '',
      image_model: '',
    }))
    lastGen.value = null
  }

  function optionModelFor(i: number): string {
    return briefs.value[i].options_model || applied.options_model
  }
  function imageModelFor(i: number): string {
    return briefs.value[i].image_model || applied.image_model
  }

  async function generateOptions(i: number, steer = '') {
    await run(`options:${i}`, `Generating options for slide ${i + 1}…`, async () => {
      const res = await api.options(briefs.value[i].slide, applied, optionModelFor(i), steer, applied.aspect_ratio)
      briefs.value[i].options = res.options
      briefs.value[i].selected_index = res.options.length ? 0 : null
      briefs.value[i].refined_description = ''
      lastGen.value = i
    })
  }

  async function regenerateOption(i: number, j: number, optionType: string, steer = '') {
    await run(`option:${i}:${j}`, `Regenerating option ${j + 1} on slide ${i + 1}…`, async () => {
      const res = await api.optionSingle(briefs.value[i].slide, applied, optionModelFor(i), optionType, steer, applied.aspect_ratio)
      briefs.value[i].options[j] = res.option
    })
  }

  async function generateImage(i: number, prompt: string) {
    await run(`image:${i}`, `Generating image for slide ${i + 1}…`, async () => {
      const res = await api.image(prompt, imageModelFor(i))
      briefs.value[i].image_data = res.image_data
    })
  }

  function selectOption(i: number, index: number) { briefs.value[i].selected_index = index }

  const generatedCount = computed(() => briefs.value.filter((b) => b.options.length).length)

  /** Generate options for every not-yet-generated slide, bounded concurrency. */
  async function generateAll(concurrency = 3) {
    const todo = briefs.value.map((_, i) => i).filter((i) => !briefs.value[i].options.length)
    let cursor = 0
    const worker = async () => {
      while (cursor < todo.length) {
        await generateOptions(todo[cursor++]) // per-slice errors handled by run()
      }
    }
    await Promise.all(Array.from({ length: Math.min(concurrency, todo.length) }, worker))
  }

  // ── Phase 4 — compile / export ───────────────────────────────────────────
  async function compile(): Promise<{ markdown: string; filename: string }> {
    return api.compile(briefs.value, applied)
  }

  /** Rasterise each slide's chosen visual in the browser for PPTX/HTML export. */
  async function collectExportImages(): Promise<Record<number, string>> {
    const out: Record<number, string> = {}
    for (const b of briefs.value) {
      const opt = b.selected_index != null ? b.options[b.selected_index] : null
      if (!opt) continue
      const r = await renderToImage(opt.type, opt.spec, b.image_data, applied.aspect_ratio)
      if (r) out[b.slide.index] = r.dataUrl
    }
    return out
  }

  async function exportDeck(fmt: 'pptx' | 'html' | 'json'): Promise<{ blob: Blob; filename: string } | undefined> {
    return run(`export:${fmt}`, `Exporting ${fmt.toUpperCase()}…`, async () => {
      const images = fmt === 'json' ? {} : await collectExportImages()
      return api.exportDeck(fmt, briefs.value, applied, images)
    })
  }

  // ── Save / Load / Autosave ───────────────────────────────────────────────
  function snapshot() {
    const images: Record<number, string> = {}
    briefs.value.forEach((b) => { if (b.image_data) images[b.slide.index] = b.image_data })
    const slidesDump = briefs.value.length ? briefs.value.map((b) => b.slide) : slides.value
    return {
      version: 1,
      settings: {
        project_name: applied.project_name, context: applied.context, target: applied.target,
        content_mode: applied.content_mode, format_mode: applied.format_mode, aspect_ratio: applied.aspect_ratio,
      },
      slides: slidesDump,
      briefs: briefs.value.map((b) => ({ ...b, image_data: b.image_data })),
      images,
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
    Object.assign(applied, JSON.parse(JSON.stringify(settings)))
    const imgs: Record<number, string> = {}
    Object.entries(snap.images || {}).forEach(([k, v]) => { imgs[Number(k)] = v as string })
    briefs.value = (snap.briefs || []).map((b: any) => ({
      slide: { index: 0, title: '', content: '', notes: '', source_format: '', ...b.slide },
      options: (b.options || []).map((o: any) => ({
        type: o.type ?? 'graph', label: o.label ?? '', description: o.description ?? '',
        spec: o.spec ?? '', image_prompt: o.image_prompt ?? '',
      })),
      selected_index: b.selected_index ?? null,
      refined_description: b.refined_description ?? '',
      image_data: b.image_data || imgs[b.slide?.index] || '',
      options_model: b.options_model ?? '',
      image_model: b.image_model ?? '',
    }))
    slides.value = (snap.slides || []).map((sl: any, i: number) => ({
      index: i, title: sl.title ?? '', content: sl.content ?? '', notes: sl.notes ?? '', source_format: sl.source_format ?? '',
    }))
    if (briefs.value.length) reviewed.value = briefs.value.map((b) => ({ ...b.slide }))
    seedSig.value = contentSig(slides.value)
  }

  async function restoreAutosave(): Promise<boolean> {
    const snap = await api.autosaveRead(applied.project_name)
    if (!snap) return false
    hydrate(snap)
    return true
  }

  // ── Undo / redo ──────────────────────────────────────────────────────────
  // A debounced watcher captures settled snapshots. undo()/redo() reproduce a
  // snapshot already on the stack; the dedupe guard in pushHistory() means the
  // watcher's follow-up capture is a no-op — no separate "restoring" flag needed.
  const undoStack: string[] = []
  const redoStack: string[] = []
  const canUndo = ref(false)
  const canRedo = ref(false)
  function _flags() { canUndo.value = undoStack.length > 1; canRedo.value = redoStack.length > 0 }
  function pushHistory() {
    const snap = JSON.stringify(snapshot())
    if (undoStack.length && undoStack[undoStack.length - 1] === snap) return // dedupe / restore
    undoStack.push(snap)
    if (undoStack.length > 50) undoStack.shift()
    redoStack.length = 0
    _flags()
  }
  function undo() {
    if (undoStack.length < 2) return
    redoStack.push(undoStack.pop() as string)
    hydrate(JSON.parse(undoStack[undoStack.length - 1]))
    _flags()
  }
  function redo() {
    const s = redoStack.pop()
    if (!s) return
    undoStack.push(s)
    hydrate(JSON.parse(s))
    _flags()
  }

  // ── Projects (multi-project switcher over autosave files) ────────────────
  const projects = ref<ProjectInfo[]>([])
  async function refreshProjects() {
    projects.value = await api.listProjects().catch(() => [])
  }
  async function loadProject(name: string) {
    const snap = await api.autosaveRead(name)
    if (snap) hydrate(snap)
  }
  async function deleteProject(name: string) {
    await api.deleteProject(name).catch(() => false)
    await refreshProjects()
  }

  // Debounced disk autosave + undo-history capture on any meaningful change.
  let autosaveTimer: number | undefined
  let historyTimer: number | undefined
  watch(
    () => [slides.value, briefs.value, applied] as const,
    () => {
      clearTimeout(historyTimer)
      historyTimer = window.setTimeout(pushHistory, 600)
      if (!slides.value.length && !briefs.value.length) return
      clearTimeout(autosaveTimer)
      autosaveTimer = window.setTimeout(() => {
        api.autosaveWrite(snapshot(), applied.project_name).catch(() => {})
      }, 1200)
    },
    { deep: true },
  )

  return {
    // state
    keyPresent, chatModels, imageModels, modelsCount, defaults,
    settings, applied, settingsApplied, dirty,
    slides, parseError, confirmed,
    rewriteSlides, rewriteAccepts, rewriteError, rewriteDone, rewriteActive,
    review, reviewError, reviewAccepts, reviewSplits, reviewed,
    briefs, lastGen, usage, busy, busyLabel,
    // derived
    effectiveSlides, generatedCount,
    // async tracking / errors
    isBusy, registerErrorSink,
    // resume
    resumeAvailable, acceptResume, dismissResume,
    // undo/redo + projects
    canUndo, canRedo, undo, redo,
    projects, refreshProjects, loadProject, deleteProject,
    // actions
    init, applySettings, clearAll,
    parseFile, loadWalkthrough, addSlide, deleteSlide, moveSlide, confirmSlides,
    reindexSlides: reindexWorking,
    runRewrite, runReview, isSplittable, proceedToEnrich,
    generateOptions, regenerateOption, generateImage, selectOption, generateAll,
    optionModelFor, imageModelFor,
    compile, exportDeck, snapshot, hydrate, restoreAutosave,
  }
})

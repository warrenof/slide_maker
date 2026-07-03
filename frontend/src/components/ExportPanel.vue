<script setup lang="ts">
import { ref, nextTick } from 'vue'
import { marked } from 'marked'
import { useDeck } from '../stores/deck'
import { captureSlide } from '../composables/useRenderer'
import SlideCanvas from './SlideCanvas.vue'
import Button from 'primevue/button'
import Message from 'primevue/message'
import SelectButton from 'primevue/selectbutton'

const deck = useDeck()
const format = ref<'Markdown' | 'PPTX' | 'HTML' | 'JSON'>('PPTX')
const formats = ['Markdown', 'PPTX', 'HTML', 'JSON']
const markdown = ref('')
const html = ref('')
const capturing = ref(false)
const rail = ref<any[]>([])

function download(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = filename; a.click()
  URL.revokeObjectURL(url)
}

async function gatherImages(): Promise<Record<number, string>> {
  capturing.value = true
  await nextTick()
  await new Promise((r) => setTimeout(r, 800)) // let charts/diagrams paint
  const images: Record<number, string> = {}
  for (let i = 0; i < deck.briefs.length; i++) {
    const b = deck.briefs[i]
    if (b.selected_index == null) continue
    const el = rail.value[i]?.frameEl?.()
    if (el) { const png = await captureSlide(el); if (png) images[b.slide.index] = png }
  }
  capturing.value = false
  return images
}

async function run() {
  if (format.value === 'Markdown') {
    const r = await deck.compile()
    markdown.value = r.markdown
    html.value = await marked.parse(r.markdown)
    download(new Blob([r.markdown], { type: 'text/markdown' }), r.filename)
    return
  }
  const fmt = format.value.toLowerCase() as 'pptx' | 'html' | 'json'
  const images = fmt === 'json' ? {} : await gatherImages()
  const res = await deck.exportDeck(fmt, images)
  if (res) download(res.blob, res.filename)
}
</script>

<template>
  <div class="export-panel">
    <SelectButton v-model="format" :options="formats" :allow-empty="false" />
    <Button :label="`Export ${format}`" :loading="deck.busy || capturing" class="mt" @click="run" />
    <p class="muted mt">
      PPTX &amp; HTML rasterise each composed slide in your browser and embed it; Markdown is the
      build spec; JSON is the structured final selection.
    </p>

    <template v-if="markdown && format === 'Markdown'">
      <Message severity="success" :closable="false" class="mt">Markdown downloaded — preview below.</Message>
      <!-- eslint-disable-next-line vue/no-v-html -->
      <div class="markdown-preview" v-html="html" />
    </template>

    <!-- Hidden capture rail: full-size composed slides rasterised for export. -->
    <div v-if="capturing" class="export-rail" aria-hidden="true">
      <div v-for="(b, i) in deck.briefs" :key="i" class="rail-slide">
        <SlideCanvas :ref="(el:any) => (rail[i] = el)"
          :option="b.selected_index != null ? b.options[b.selected_index] : null"
          :ratio="deck.applied.aspect_ratio" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.export-panel { display: flex; flex-direction: column; gap: 0.25rem; }
.mt { margin-top: 0.75rem; }
.muted { color: var(--p-text-muted-color, #6b7280); font-size: 0.85rem; }
.export-rail { position: fixed; left: -20000px; top: 0; width: 1000px; }
.rail-slide { width: 1000px; }
.markdown-preview { background: #fff; border: 1px solid #e5e7eb; border-radius: 6px; padding: 1rem; margin-top: 0.75rem; max-height: 50vh; overflow: auto; }
</style>

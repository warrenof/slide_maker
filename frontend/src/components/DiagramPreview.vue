<script setup lang="ts">
import { ref, computed, watch, onMounted, nextTick } from 'vue'
import DOMPurify from 'dompurify'
import { api } from '../api'
import { getMermaid, getVegaEmbed, nextId } from '../composables/useRenderer'
import type { RenderPayload } from '../types'

const props = defineProps<{
  type: string
  spec: string
  imageData: string
  ratio: string
}>()

const payload = ref<RenderPayload | null>(null)
const host = ref<HTMLElement | null>(null)
const mermaidSvg = ref('')
const error = ref('')

let renderSeq = 0

async function refresh() {
  const seq = ++renderSeq
  error.value = ''
  mermaidSvg.value = ''
  try {
    const p = await api.render(props.type, props.spec, props.imageData, props.ratio)
    if (seq !== renderSeq) return // a newer render superseded this one
    payload.value = p
    await nextTick()
    await paint(seq)
  } catch (e: any) {
    error.value = e?.response?.data?.detail || String(e)
  }
}

async function paint(seq: number) {
  const p = payload.value
  if (!p) return
  if (p.kind === 'mermaid') {
    try {
      const mermaid = await getMermaid()
      const { svg } = await mermaid.render(nextId(), p.payload)
      if (seq === renderSeq) mermaidSvg.value = svg
    } catch (e: any) {
      error.value = `Mermaid error: ${e?.message || e}`
    }
  } else if (p.kind === 'vega') {
    await nextTick()
    if (host.value && seq === renderSeq) {
      try {
        const embed = await getVegaEmbed()
        await embed(host.value, p.payload, { actions: false, renderer: 'svg' })
      } catch (e: any) {
        error.value = `Chart error: ${e?.message || e}`
      }
    }
  }
}

// Debounce so editing a spec doesn't hit /api/render on every keystroke.
let debounceTimer: number | undefined
function scheduleRefresh() {
  clearTimeout(debounceTimer)
  debounceTimer = window.setTimeout(refresh, 400)
}

// Defense-in-depth: the server already strips <script> (src/diagrams/web.py),
// but sanitise the layout HTML again client-side before injecting it.
const safeHtml = computed(() =>
  payload.value?.kind === 'html'
    ? DOMPurify.sanitize(payload.value.payload, { ADD_TAGS: ['style'] })
    : '',
)

onMounted(refresh)
watch(() => [props.type, props.spec, props.imageData, props.ratio], scheduleRefresh)
</script>

<template>
  <div class="diagram-preview">
    <div v-if="error" style="color: #b00">{{ error }}</div>
    <template v-else-if="payload">
      <!-- eslint-disable vue/no-v-html -->
      <div v-if="payload.kind === 'mermaid'" v-html="mermaidSvg" />
      <div v-else-if="payload.kind === 'vega'" ref="host" />
      <div v-else-if="payload.kind === 'html'" v-html="safeHtml" />
      <img v-else-if="payload.kind === 'image'" :src="payload.payload" alt="Generated visual" />
      <em v-else-if="payload.kind === 'empty'" class="muted">{{ payload.payload }}</em>
      <div v-else style="color: #b00">{{ payload.payload }}</div>
      <!-- eslint-enable -->
    </template>
  </div>
</template>

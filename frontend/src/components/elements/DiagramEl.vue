<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { api } from '../../api'
import { getMermaid, nextId } from '../../composables/useRenderer'
import type { SlideElement } from '../../types'

const props = defineProps<{ element: SlideElement; ratio: string }>()
const svg = ref('')
const error = ref('')
let seq = 0

async function draw() {
  const mine = ++seq
  error.value = ''
  svg.value = ''
  const spec = props.element.spec || ''
  if (!spec) return
  try {
    const payload = await api.render('diagram', spec, '', props.ratio)
    if (mine !== seq) return
    if (payload.kind !== 'mermaid') { error.value = String(payload.payload); return }
    const mermaid = await getMermaid()
    const { svg: out } = await mermaid.render(nextId('d'), payload.payload)
    if (mine === seq) svg.value = out
  } catch (e: any) {
    error.value = `Diagram error: ${e?.message || e}`
  }
}

onMounted(draw)
watch(() => [props.element.spec, props.ratio], draw)
</script>

<template>
  <div class="diagram-el">
    <div v-if="error" class="el-error">{{ error }}</div>
    <!-- eslint-disable-next-line vue/no-v-html -->
    <div v-else class="diagram-host" v-html="svg" />
  </div>
</template>

<style scoped>
.diagram-el { width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; }
.diagram-host { width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; }
.diagram-host :deep(svg) { max-width: 100%; max-height: 100%; }
.el-error { color: #b00; font-size: 0.85rem; }
</style>

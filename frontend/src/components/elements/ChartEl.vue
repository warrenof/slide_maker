<script setup lang="ts">
import { ref, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../../api'
import { getPlotly } from '../../composables/useRenderer'
import type { SlideElement } from '../../types'

const props = defineProps<{ element: SlideElement; ratio: string }>()
const host = ref<HTMLElement | null>(null)
const error = ref('')
let seq = 0

async function draw() {
  const mine = ++seq
  error.value = ''
  const spec = props.element.spec || ''
  if (!spec || !host.value) return
  try {
    const payload = await api.render('chart', spec, '', props.ratio)
    if (mine !== seq || !host.value) return
    if (payload.kind !== 'plotly') { error.value = String(payload.payload); return }
    const fig = payload.payload
    const layout = { ...(fig.layout || {}), autosize: true }
    delete layout.width
    delete layout.height
    const Plotly = await getPlotly()
    if (mine !== seq || !host.value) return
    await Plotly.newPlot(host.value, fig.data || [], layout,
      { displayModeBar: false, staticPlot: true, responsive: true })
  } catch (e: any) {
    error.value = e?.response?.data?.detail || e?.message || String(e)
  }
}

onMounted(draw)
watch(() => [props.element.spec, props.ratio], draw)
onBeforeUnmount(async () => { if (host.value) (await getPlotly()).purge(host.value) })
</script>

<template>
  <div class="chart-el">
    <div v-if="error" class="el-error">{{ error }}</div>
    <div v-show="!error" ref="host" class="chart-host" />
  </div>
</template>

<style scoped>
.chart-el { width: 100%; height: 100%; }
.chart-host { width: 100%; height: 100%; min-height: 120px; }
.el-error { color: #b00; font-size: 0.85rem; }
</style>

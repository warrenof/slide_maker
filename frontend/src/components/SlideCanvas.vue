<script setup lang="ts">
import { ref, computed, watch, onMounted, onBeforeUnmount, nextTick } from 'vue'
import SlideElementView from './elements/SlideElementView.vue'
import type { SlideOption, SlideElement } from '../types'

const props = withDefaults(defineProps<{
  option: SlideOption | null
  ratio?: string
  title?: string
}>(), { ratio: '16:9', title: '' })

const emit = defineEmits<{ (e: 'overflow', v: number): void }>()

// Fixed design resolution — text sizes stay consistent; the frame is then scaled
// to fit whatever container it sits in (displayScale), and content that still
// overflows the frame is scaled down (fitScale) with a badge.
const DESIGN_W = 1000
const designH = computed(() => (props.ratio === '4:3' ? 750 : 563))

const outer = ref<HTMLElement | null>(null)
const frame = ref<HTMLElement | null>(null)
const content = ref<HTMLElement | null>(null)
const displayScale = ref(1)
const fitScale = ref(1)

const assertion = computed<SlideElement | null>(
  () => props.option?.elements.find((e) => e.kind === 'assertion') || null,
)
const body = computed<SlideElement[]>(
  () => (props.option?.elements || []).filter((e) => e.kind !== 'assertion'),
)
const bodyClass = computed(() => `body-${props.option?.layout || 'single-visual'}`)

const overflowPct = computed(() => Math.round(fitScale.value * 100))
const overflows = computed(() => fitScale.value < 0.985)

let ro: ResizeObserver | null = null
function measureDisplay() {
  if (outer.value) displayScale.value = outer.value.clientWidth / DESIGN_W
}
async function measureFit() {
  fitScale.value = 1
  await nextTick()
  if (!content.value) return
  const sh = content.value.scrollHeight
  const sw = content.value.scrollWidth
  const s = Math.min(1, designH.value / Math.max(sh, 1), DESIGN_W / Math.max(sw, 1))
  fitScale.value = s < 1 ? s : 1
  emit('overflow', overflowPct.value)
}

onMounted(() => {
  measureDisplay()
  ro = new ResizeObserver(measureDisplay)
  if (outer.value) ro.observe(outer.value)
  // Let charts/diagrams paint before measuring overflow.
  setTimeout(measureFit, 350)
})
onBeforeUnmount(() => ro?.disconnect())
watch(() => props.option, () => setTimeout(measureFit, 350), { deep: true })
watch(() => props.ratio, () => { measureDisplay(); setTimeout(measureFit, 350) })

defineExpose({ frameEl: () => frame.value })
</script>

<template>
  <div ref="outer" class="canvas-outer" :style="{ aspectRatio: `${DESIGN_W} / ${designH}` }">
    <div ref="frame" class="canvas-frame"
      :style="{ width: DESIGN_W + 'px', height: designH + 'px', transform: `scale(${displayScale})` }">
      <div ref="content" class="canvas-content"
        :style="{ transform: `scale(${fitScale})`, width: (100 / fitScale) + '%', height: (100 / fitScale) + '%' }">
        <div v-if="!option" class="empty-slide">No slide yet</div>
        <template v-else>
          <div v-if="assertion" class="zone-assertion">
            <SlideElementView :element="assertion" :ratio="ratio" />
          </div>
          <div class="zone-body" :class="bodyClass">
            <SlideElementView v-for="(el, i) in body" :key="i" :element="el" :ratio="ratio" class="body-item" />
          </div>
        </template>
      </div>
    </div>
    <span v-if="overflows" class="overflow-badge" :title="`Content scaled to ${overflowPct}% to fit`">
      ⚠ {{ overflowPct }}%
    </span>
  </div>
</template>

<style scoped>
.canvas-outer { position: relative; width: 100%; overflow: hidden; }
.canvas-frame {
  position: absolute; top: 0; left: 0; transform-origin: top left;
  background: #fff; border: 1px solid #ddd; box-sizing: border-box;
}
.canvas-content {
  transform-origin: top left; box-sizing: border-box; padding: 3%;
  display: flex; flex-direction: column; gap: 3%;
}
.empty-slide { color: #999; font-style: italic; margin: auto; }
.zone-assertion { flex: 0 0 auto; }
.zone-body { flex: 1 1 auto; min-height: 0; display: flex; gap: 3%; }

/* Layout arrangements */
.body-single-visual, .body-assertion-evidence, .body-timeline { flex-direction: column; }
.body-two-column, .body-comparison { flex-direction: row; }
.body-two-column > .body-item, .body-comparison > .body-item { flex: 1 1 0; min-width: 0; }
.body-timeline { flex-direction: row; align-items: stretch; }
.body-big-number { flex-direction: column; align-items: center; justify-content: center; }
.body-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 3%; }
.body-item { min-width: 0; }
.body-single-visual > .body-item, .body-assertion-evidence > .body-item { flex: 1 1 auto; min-height: 0; }

.overflow-badge {
  position: absolute; top: 6px; right: 6px; z-index: 5;
  background: #d97706; color: #fff; font-size: 0.7rem; font-weight: 700;
  padding: 2px 6px; border-radius: 4px;
}
</style>

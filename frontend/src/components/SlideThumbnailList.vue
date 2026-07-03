<script setup lang="ts">
import { ref, nextTick } from 'vue'
import { useSortable } from '@vueuse/integrations/useSortable'
import { useDeck } from '../stores/deck'
import SlideCanvas from './SlideCanvas.vue'
import Button from 'primevue/button'

const props = defineProps<{ mode: 'parse' | 'design'; selected: number }>()
const emit = defineEmits<{ (e: 'select', i: number): void }>()
const deck = useDeck()

const listEl = ref<HTMLElement | null>(null)
if (props.mode === 'parse') {
  useSortable(listEl, deck.slides, {
    handle: '.thumb-handle', animation: 150,
    onEnd: () => nextTick(() => deck.reindexSlides()),
  } as any)
}

function status(i: number): string {
  const b = deck.briefs[i]
  if (!b?.options.length) return 'empty'
  return b.selected_index != null ? 'done' : 'pick'
}
</script>

<template>
  <div class="thumb-rail">
    <div ref="listEl" class="thumb-list">
      <!-- Parse: title + preview, drag to reorder -->
      <template v-if="mode === 'parse'">
        <div v-for="(s, i) in deck.slides" :key="i" class="thumb parse-thumb"
          :class="{ active: i === selected }" @click="emit('select', i)">
          <span class="thumb-handle" title="Drag to reorder"><i class="pi pi-bars" /></span>
          <div class="thumb-body">
            <div class="thumb-title"><span class="num">{{ i + 1 }}</span> {{ s.title || 'Untitled' }}</div>
            <div class="thumb-preview">{{ s.content.slice(0, 80) }}</div>
          </div>
        </div>
      </template>

      <!-- Design: mini composed-slide preview -->
      <template v-else>
        <div v-for="(b, i) in deck.briefs" :key="i" class="thumb design-thumb"
          :class="{ active: i === selected }" @click="emit('select', i)">
          <div class="thumb-num-row">
            <span class="num">{{ i + 1 }}</span>
            <span class="dot" :class="status(i)" />
          </div>
          <div class="thumb-canvas">
            <SlideCanvas :option="b.selected_index != null ? b.options[b.selected_index] : null"
              :ratio="deck.applied.aspect_ratio" />
          </div>
        </div>
      </template>
    </div>

    <Button v-if="mode === 'parse'" label="＋ Add slide" text size="small" class="add-btn" @click="deck.addSlide()" />
  </div>
</template>

<style scoped>
.thumb-rail { display: flex; flex-direction: column; height: 100%; }
.thumb-list { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 0.5rem; padding: 0.25rem; }
.thumb { border: 1px solid var(--p-content-border-color, #e5e7eb); border-radius: 8px; cursor: pointer; background: var(--p-content-background, #fff); }
.thumb.active { border-color: var(--p-primary-color, #10b981); box-shadow: 0 0 0 1px var(--p-primary-color, #10b981); }
.parse-thumb { display: flex; align-items: flex-start; gap: 0.35rem; padding: 0.5rem; }
.thumb-handle { cursor: grab; color: #9ca3af; padding-top: 2px; }
.thumb-title { font-size: 0.85rem; font-weight: 600; }
.thumb-preview { font-size: 0.75rem; color: #6b7280; margin-top: 0.15rem; }
.num { display: inline-block; min-width: 1.2rem; color: #6b7280; font-variant-numeric: tabular-nums; }
.design-thumb { padding: 0.4rem; }
.thumb-num-row { display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.25rem; }
.thumb-canvas { pointer-events: none; }
.dot { width: 8px; height: 8px; border-radius: 50%; background: #d1d5db; }
.dot.done { background: #10b981; }
.dot.pick { background: #d97706; }
.add-btn { margin-top: 0.5rem; }
</style>

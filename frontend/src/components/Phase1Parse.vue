<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'
import { useSortable } from '@vueuse/integrations/useSortable'
import { useDeck } from '../stores/deck'
import FileUpload from 'primevue/fileupload'
import Button from 'primevue/button'
import Message from 'primevue/message'
import InputText from 'primevue/inputtext'
import Textarea from 'primevue/textarea'

const deck = useDeck()

function onSelect(e: { files: File[] }) {
  if (e.files && e.files[0]) deck.parseFile(e.files[0])
}

const expanded = ref<Set<number>>(new Set())
function toggle(i: number) {
  const s = new Set(expanded.value)
  s.has(i) ? s.delete(i) : s.add(i)
  expanded.value = s
}

// Drag-and-drop reorder (↑/↓ buttons remain as an accessible fallback).
const listEl = ref<HTMLElement | null>(null)
// Cast options: @vueuse's option type doesn't surface all SortableJS keys
// (handle/animation) without @types/sortablejs, but they pass straight through.
useSortable(listEl, deck.slides, {
  handle: '.drag-handle',
  animation: 150,
  onEnd: () => nextTick(() => deck.reindexSlides()),
} as any)

watch(() => deck.slides.length, () => { expanded.value = new Set() })
</script>

<template>
  <section class="phase">
    <div class="phase-title">Phase 1 — Upload &amp; Parse</div>

    <div class="row" style="align-items: center">
      <FileUpload mode="basic" :auto="false" custom-upload
        choose-label="Upload deck (.pptx .html .md .txt)"
        accept=".pptx,.html,.htm,.md,.txt" @select="onSelect" />
      <span class="muted">— or —</span>
      <Button label="Load walkthrough deck →" outlined :loading="deck.isBusy('parse')"
        @click="deck.loadWalkthrough()" />
    </div>

    <Message v-if="deck.parseError" severity="error" :closable="false" style="margin-top: 1rem">
      Parse error: {{ deck.parseError }}
    </Message>

    <div v-if="deck.slides.length" style="margin-top: 1rem">
      <p class="muted">
        <strong>{{ deck.slides.length }} slide(s)</strong> — drag <i class="pi pi-bars" /> to reorder,
        edit text, add or delete, then confirm.
      </p>

      <div ref="listEl" class="slide-list">
        <div v-for="(s, i) in deck.slides" :key="i" class="slide-row">
          <div class="slide-row-head">
            <span class="drag-handle" title="Drag to reorder"><i class="pi pi-bars" /></span>
            <button class="slide-title-btn" @click="toggle(i)">
              <span class="slide-num">Slide {{ i + 1 }}:</span> {{ s.title || 'Untitled' }}
              <i :class="expanded.has(i) ? 'pi pi-chevron-down' : 'pi pi-chevron-right'" />
            </button>
            <Button icon="pi pi-arrow-up" text rounded :disabled="i === 0" @click="deck.moveSlide(i, -1)" />
            <Button icon="pi pi-arrow-down" text rounded :disabled="i === deck.slides.length - 1" @click="deck.moveSlide(i, 1)" />
            <Button icon="pi pi-times" text rounded severity="danger" @click="deck.deleteSlide(i)" />
          </div>
          <div v-if="expanded.has(i)" class="stack slide-row-body">
            <div class="field">
              <label>Title</label>
              <InputText v-model="s.title" />
            </div>
            <div class="field">
              <label>Content</label>
              <Textarea v-model="s.content" rows="4" auto-resize />
            </div>
            <div class="field">
              <label>Notes (optional)</label>
              <InputText v-model="s.notes" />
            </div>
          </div>
        </div>
      </div>

      <div class="row" style="margin-top: 1rem; align-items: center">
        <Button label="＋ Add blank slide" outlined @click="deck.addSlide()" />
        <div class="spacer" />
        <Button label="Confirm slides ✓" @click="deck.confirmSlides()" />
      </div>
      <Message v-if="deck.confirmed.length" severity="success" :closable="false" style="margin-top: 0.75rem">
        {{ deck.confirmed.length }} slides confirmed.
      </Message>
    </div>
  </section>
</template>

<style scoped>
.slide-list { display: flex; flex-direction: column; gap: 0.5rem; }
.slide-row { border: 1px solid var(--p-content-border-color, #e5e7eb); border-radius: 6px; background: var(--p-content-background, #fff); }
.slide-row-head { display: flex; align-items: center; gap: 0.35rem; padding: 0.35rem 0.5rem; }
.drag-handle { cursor: grab; color: var(--p-text-muted-color, #9ca3af); padding: 0 0.35rem; }
.slide-title-btn {
  flex: 1; text-align: left; background: none; border: none; cursor: pointer;
  color: var(--p-text-color, #1a1a1a); font-size: 0.95rem; padding: 0.25rem;
  display: flex; align-items: center; gap: 0.4rem;
}
.slide-row-body { padding: 0 0.75rem 0.75rem; }
</style>

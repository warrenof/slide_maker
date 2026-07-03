<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useDeck } from '../stores/deck'
import SlideThumbnailList from './SlideThumbnailList.vue'
import FileUpload from 'primevue/fileupload'
import Button from 'primevue/button'
import Message from 'primevue/message'
import InputText from 'primevue/inputtext'
import Textarea from 'primevue/textarea'

const deck = useDeck()
const sel = ref(0)
const current = computed(() => deck.slides[sel.value] || null)

watch(() => deck.slides.length, (n) => { if (sel.value >= n) sel.value = Math.max(0, n - 1) })

function onSelect(e: { files: File[] }) { if (e.files?.[0]) deck.parseFile(e.files[0]) }
function del() { deck.deleteSlide(sel.value); if (sel.value > 0) sel.value-- }
</script>

<template>
  <div class="parse">
    <!-- Empty state -->
    <div v-if="!deck.slides.length" class="empty">
      <h2>Start your deck</h2>
      <div class="row">
        <FileUpload mode="basic" :auto="false" custom-upload
          choose-label="Upload deck (.pptx .html .md .txt)"
          accept=".pptx,.html,.htm,.md,.txt" @select="onSelect" />
        <span class="muted">— or —</span>
        <Button label="Load walkthrough deck →" outlined :loading="deck.isBusy('parse')" @click="deck.loadWalkthrough()" />
      </div>
      <Message v-if="deck.parseError" severity="error" :closable="false" class="mt">{{ deck.parseError }}</Message>
    </div>

    <!-- Editor: thumbnail rail + focus form -->
    <div v-else class="editor">
      <aside class="rail"><SlideThumbnailList mode="parse" :selected="sel" @select="sel = $event" /></aside>

      <main class="focus" v-if="current">
        <div class="focus-head">
          <h2>Slide {{ sel + 1 }} of {{ deck.slides.length }}</h2>
          <div class="spacer" />
          <Button icon="pi pi-arrow-up" text rounded :disabled="sel === 0" @click="deck.moveSlide(sel, -1)" />
          <Button icon="pi pi-arrow-down" text rounded :disabled="sel === deck.slides.length - 1" @click="deck.moveSlide(sel, 1)" />
          <Button icon="pi pi-trash" text rounded severity="danger" @click="del" />
        </div>
        <div class="field">
          <label>Title</label>
          <InputText v-model="current.title" />
        </div>
        <div class="field">
          <label>Content</label>
          <Textarea v-model="current.content" rows="10" auto-resize />
        </div>
        <div class="field">
          <label>Notes (optional)</label>
          <InputText v-model="current.notes" />
        </div>
        <div class="row end">
          <Button label="Confirm slides → Structure" @click="deck.confirmSlides()" />
        </div>
      </main>
    </div>
  </div>
</template>

<style scoped>
.parse { height: 100%; }
.empty { max-width: 720px; margin: 3rem auto; text-align: center; display: flex; flex-direction: column; gap: 1rem; align-items: center; }
.empty .row { justify-content: center; }
.editor { display: grid; grid-template-columns: 260px 1fr; gap: 1.5rem; height: 100%; }
.rail { border-right: 1px solid var(--p-content-border-color, #e5e7eb); padding-right: 0.5rem; min-height: 0; }
.focus { display: flex; flex-direction: column; gap: 1rem; padding: 0.5rem 0.5rem 2rem; overflow-y: auto; }
.focus-head { display: flex; align-items: center; gap: 0.5rem; }
.focus-head h2 { margin: 0; }
.row { display: flex; gap: 1rem; align-items: center; flex-wrap: wrap; }
.row.end { justify-content: flex-end; }
.field { display: flex; flex-direction: column; gap: 0.35rem; }
.field label { font-weight: 600; font-size: 0.85rem; }
.spacer { flex: 1; }
.muted { color: var(--p-text-muted-color, #6b7280); }
.mt { margin-top: 1rem; }
</style>

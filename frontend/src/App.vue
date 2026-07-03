<script setup lang="ts">
import { onMounted, onUnmounted, ref, computed } from 'vue'
import { useToast } from 'primevue/usetoast'
import { useDeck } from './stores/deck'
import ProgressBar from 'primevue/progressbar'
import Toast from 'primevue/toast'
import Button from 'primevue/button'
import Message from 'primevue/message'

import PhaseNav from './components/PhaseNav.vue'
import Phase0Setup from './components/Phase0Setup.vue'
import Phase1Parse from './components/Phase1Parse.vue'
import Phase15Rewrite from './components/Phase15Rewrite.vue'
import Phase2Review from './components/Phase2Review.vue'
import Phase3Enrich from './components/Phase3Enrich.vue'
import Phase4Export from './components/Phase4Export.vue'
import SaveLoad from './components/SaveLoad.vue'
import UsageFooter from './components/UsageFooter.vue'

const deck = useDeck()
const toast = useToast()

// Surface store/API errors as toasts (the store lives outside a component setup).
deck.registerErrorSink((msg: string) =>
  toast.add({ severity: 'error', summary: 'Something went wrong', detail: msg, life: 6000 }),
)

// Dark mode — Aura is configured with darkModeSelector '.app-dark' in main.ts.
const dark = ref(localStorage.getItem('sm-dark') === '1')
function applyDark() {
  document.documentElement.classList.toggle('app-dark', dark.value)
  localStorage.setItem('sm-dark', dark.value ? '1' : '0')
}
function toggleDark() { dark.value = !dark.value; applyDark() }
applyDark()

// Undo / redo keyboard shortcuts.
function onKey(e: KeyboardEvent) {
  if (!(e.metaKey || e.ctrlKey)) return
  if (e.key.toLowerCase() === 'z' && !e.shiftKey) { e.preventDefault(); deck.undo() }
  else if ((e.key.toLowerCase() === 'z' && e.shiftKey) || e.key.toLowerCase() === 'y') { e.preventDefault(); deck.redo() }
}

onMounted(() => {
  deck.init()
  window.addEventListener('keydown', onKey)
})
onUnmounted(() => window.removeEventListener('keydown', onKey))

const showRewrite = computed(() => deck.rewriteActive)
const showReview = computed(() => deck.confirmed.length > 0)
const showEnrich = computed(() => deck.reviewed.length > 0)
const showExport = computed(() => deck.briefs.length > 0)
</script>

<template>
  <ProgressBar v-if="deck.busy" mode="indeterminate" class="busy-bar" style="height: 3px" />
  <Toast />
  <div class="page">
    <header class="app-header">
      <div class="grow">
        <h1 style="margin-bottom: 0.25rem">Slide Enrichment Pipeline</h1>
        <p class="muted" style="margin: 0">
          Upload a slide deck or outline and enrich each slide with smart diagram options —
          producing a clear, exportable brief for any slide maker.
        </p>
      </div>
      <Button icon="pi pi-undo" rounded text aria-label="Undo" title="Undo (⌘Z)"
        :disabled="!deck.canUndo" @click="deck.undo()" />
      <Button icon="pi pi-refresh" rounded text aria-label="Redo" title="Redo (⌘⇧Z)"
        :disabled="!deck.canRedo" @click="deck.redo()" />
      <Button :icon="dark ? 'pi pi-sun' : 'pi pi-moon'" rounded text
        :aria-label="dark ? 'Light mode' : 'Dark mode'" @click="toggleDark" />
    </header>

    <Message v-if="deck.resumeAvailable" severity="info" :closable="false" class="resume-banner">
      <span class="grow">A previous session was found on disk. Resume where you left off?</span>
      <Button label="Resume" size="small" @click="deck.acceptResume()" />
      <Button label="Dismiss" size="small" text @click="deck.dismissResume()" />
    </Message>

    <PhaseNav />

    <div id="phase-setup"><Phase0Setup /></div>
    <div id="phase-parse"><Phase1Parse /></div>
    <div v-if="showRewrite" id="phase-rewrite"><Phase15Rewrite /></div>
    <div v-if="showReview" id="phase-review"><Phase2Review /></div>
    <div v-if="showEnrich" id="phase-enrich"><Phase3Enrich /></div>
    <div v-if="showExport" id="phase-export"><Phase4Export /></div>
    <SaveLoad />
  </div>

  <UsageFooter />
</template>

<style scoped>
.app-header { display: flex; align-items: flex-start; gap: 1rem; }
.resume-banner :deep(.p-message-text) { display: flex; align-items: center; gap: 0.5rem; width: 100%; }
</style>

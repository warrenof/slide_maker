<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useToast } from 'primevue/usetoast'
import { useDeck } from './stores/deck'
import ProgressBar from 'primevue/progressbar'
import Toast from 'primevue/toast'
import Button from 'primevue/button'
import Message from 'primevue/message'

import TopNav from './components/TopNav.vue'
import UtilityDrawer from './components/UtilityDrawer.vue'
import PhaseParse from './components/PhaseParse.vue'
import PhaseStructure from './components/PhaseStructure.vue'
import PhaseDesign from './components/PhaseDesign.vue'

const deck = useDeck()
const toast = useToast()

deck.registerErrorSink((msg: string) =>
  toast.add({ severity: 'error', summary: 'Something went wrong', detail: msg, life: 6000 }))

const dark = ref(localStorage.getItem('sm-dark') === '1')
function applyDark() {
  document.documentElement.classList.toggle('app-dark', dark.value)
  localStorage.setItem('sm-dark', dark.value ? '1' : '0')
}
function toggleDark() { dark.value = !dark.value; applyDark() }
applyDark()

function onKey(e: KeyboardEvent) {
  if (!(e.metaKey || e.ctrlKey)) return
  if (e.key.toLowerCase() === 'z' && !e.shiftKey) { e.preventDefault(); deck.undo() }
  else if ((e.key.toLowerCase() === 'z' && e.shiftKey) || e.key.toLowerCase() === 'y') { e.preventDefault(); deck.redo() }
}

onMounted(() => { deck.init(); window.addEventListener('keydown', onKey) })
onUnmounted(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <ProgressBar v-if="deck.busy" mode="indeterminate" class="busy-bar" style="height: 3px" />
  <Toast />
  <TopNav :dark="dark" @toggle-dark="toggleDark" />

  <Message v-if="deck.resumeAvailable" severity="info" :closable="false" class="resume-banner">
    <span class="grow">A previous session was found on disk. Resume where you left off?</span>
    <Button label="Resume" size="small" @click="deck.acceptResume()" />
    <Button label="Dismiss" size="small" text @click="deck.dismissResume()" />
  </Message>

  <main class="stage">
    <PhaseParse v-show="deck.activeTab === 'parse'" />
    <PhaseStructure v-if="deck.activeTab === 'structure'" />
    <PhaseDesign v-if="deck.activeTab === 'design'" />
  </main>

  <UtilityDrawer />
</template>

<style scoped>
.busy-bar { position: fixed; top: 0; left: 0; right: 0; z-index: 50; }
.stage { padding: 1.25rem 1.5rem; height: calc(100vh - 58px); box-sizing: border-box; }
.resume-banner { margin: 0.5rem 1.5rem; }
.resume-banner :deep(.p-message-text) { display: flex; align-items: center; gap: 0.5rem; width: 100%; }
.grow { flex: 1; }
</style>

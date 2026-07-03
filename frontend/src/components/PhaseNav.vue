<script setup lang="ts">
import { computed } from 'vue'
import { useDeck } from '../stores/deck'

const deck = useDeck()

interface Step { id: string; label: string; done: boolean; enabled: boolean }

const steps = computed<Step[]>(() => {
  const s: Step[] = [
    { id: 'phase-setup', label: 'Setup', done: deck.settingsApplied, enabled: true },
    { id: 'phase-parse', label: 'Upload', done: deck.confirmed.length > 0, enabled: true },
  ]
  if (deck.rewriteActive) {
    s.push({ id: 'phase-rewrite', label: 'Rewrite', done: deck.rewriteDone, enabled: true })
  }
  s.push({ id: 'phase-review', label: 'Review', done: deck.reviewed.length > 0, enabled: deck.confirmed.length > 0 })
  s.push({ id: 'phase-enrich', label: 'Enrich', done: deck.generatedCount > 0 && deck.generatedCount === deck.briefs.length, enabled: deck.reviewed.length > 0 })
  s.push({ id: 'phase-export', label: 'Export', done: false, enabled: deck.briefs.length > 0 })
  return s
})

function go(step: Step) {
  if (!step.enabled) return
  document.getElementById(step.id)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}
</script>

<template>
  <nav class="phase-nav">
    <button v-for="(step, i) in steps" :key="step.id" class="phase-chip"
      :class="{ done: step.done, disabled: !step.enabled }"
      :disabled="!step.enabled" @click="go(step)">
      <span class="chip-mark">{{ step.done ? '✓' : i + 1 }}</span>
      {{ step.label }}
    </button>
  </nav>
</template>

<style scoped>
.phase-nav {
  position: sticky;
  top: 0;
  z-index: 30;
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  padding: 0.6rem 0;
  margin-bottom: 0.5rem;
  background: var(--p-content-background, #f8f9fa);
  border-bottom: 1px solid var(--p-content-border-color, #e5e7eb);
}
.phase-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  border: 1px solid var(--p-content-border-color, #d1d5db);
  background: var(--p-content-background, #fff);
  color: var(--p-text-color, #1a1a1a);
  border-radius: 999px;
  padding: 0.25rem 0.75rem;
  font-size: 0.85rem;
  cursor: pointer;
}
.phase-chip:hover:not(.disabled) { border-color: var(--p-primary-color, #10b981); }
.phase-chip.done { border-color: var(--p-primary-color, #10b981); }
.phase-chip.disabled { opacity: 0.45; cursor: not-allowed; }
.chip-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 1.15rem;
  height: 1.15rem;
  border-radius: 50%;
  background: var(--p-primary-color, #10b981);
  color: #fff;
  font-size: 0.7rem;
  font-weight: 700;
}
.phase-chip:not(.done) .chip-mark { background: var(--p-text-muted-color, #9ca3af); }
</style>

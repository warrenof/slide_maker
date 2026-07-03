<script setup lang="ts">
import { computed } from 'vue'
import { useDeck } from '../stores/deck'
import Button from 'primevue/button'

defineProps<{ dark: boolean }>()
const emit = defineEmits<{ (e: 'toggle-dark'): void }>()
const deck = useDeck()

const tabs = computed(() => [
  { id: 'parse' as const, label: 'Parse', enabled: true },
  { id: 'structure' as const, label: 'Structure', enabled: deck.confirmed.length > 0 },
  { id: 'design' as const, label: 'Design', enabled: deck.briefs.length > 0 },
])

const cost = computed(() => (deck.usage.cost ? `$${deck.usage.cost.toFixed(4)}` : '$0.00'))
</script>

<template>
  <header class="topnav">
    <div class="brand">Slide Maker</div>

    <nav class="tabs">
      <button v-for="t in tabs" :key="t.id" class="tab" :class="{ active: deck.activeTab === t.id }"
        :disabled="!t.enabled" @click="deck.setTab(t.id)">{{ t.label }}</button>
    </nav>

    <div class="spacer" />

    <div class="cost" :title="`${deck.usage.calls} API calls · ${deck.usage.total_tokens.toLocaleString()} tokens`">
      <i class="pi pi-dollar" /> {{ cost }}
      <span class="muted">· {{ deck.usage.calls }} calls</span>
      <span v-if="deck.busy" class="busy-dot" :title="deck.busyLabel" />
    </div>

    <Button icon="pi pi-undo" rounded text :disabled="!deck.canUndo" title="Undo (⌘Z)" @click="deck.undo()" />
    <Button icon="pi pi-refresh" rounded text :disabled="!deck.canRedo" title="Redo (⌘⇧Z)" @click="deck.redo()" />
    <Button :icon="dark ? 'pi pi-sun' : 'pi pi-moon'" rounded text @click="emit('toggle-dark')" />
    <Button icon="pi pi-cog" rounded :severity="deck.readyToExport ? 'success' : 'secondary'"
      :text="!deck.readyToExport" title="Settings & Export" @click="deck.drawerOpen = true" />
  </header>
</template>

<style scoped>
.topnav {
  display: flex; align-items: center; gap: 0.75rem;
  padding: 0.6rem 1rem; border-bottom: 1px solid var(--p-content-border-color, #e5e7eb);
  background: var(--p-content-background, #fff); position: sticky; top: 0; z-index: 40;
}
.brand { font-weight: 700; font-size: 1.05rem; }
.tabs { display: flex; gap: 0.25rem; margin-left: 1rem; }
.tab {
  border: none; background: transparent; cursor: pointer; padding: 0.5rem 1rem;
  border-radius: 8px; font-size: 0.95rem; color: var(--p-text-color, #1a1a1a);
}
.tab:hover:not(:disabled) { background: var(--p-content-hover-background, #f1f5f9); }
.tab.active { background: var(--p-primary-color, #10b981); color: #fff; font-weight: 600; }
.tab:disabled { opacity: 0.4; cursor: not-allowed; }
.spacer { flex: 1; }
.cost { font-size: 0.85rem; display: flex; align-items: center; gap: 0.35rem; }
.busy-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--p-primary-color, #10b981); animation: pulse 1s infinite; }
@keyframes pulse { 50% { opacity: 0.3; } }
.muted { color: var(--p-text-muted-color, #6b7280); }
</style>

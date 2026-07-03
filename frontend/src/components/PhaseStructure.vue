<script setup lang="ts">
import { useDeck } from '../stores/deck'
import { FRAMEWORKS } from '../types'
import Button from 'primevue/button'
import Card from 'primevue/card'
import Select from 'primevue/select'
import Message from 'primevue/message'
import ToggleSwitch from 'primevue/toggleswitch'

const deck = useDeck()
</script>

<template>
  <div class="structure">
    <div class="head">
      <h2>Structure the deck</h2>
      <p class="muted">
        Restructure your content into an information-architecture framework. Each slide gets one
        clear assertion and its supporting points, which drive the composed designs in the next step.
      </p>
    </div>

    <!-- Phase 1.5 rewrite review (only when content mode ≠ keep) -->
    <section v-if="deck.rewriteActive && deck.rewriteDone" class="rewrite">
      <h3>Content rewrite ({{ deck.applied.content_mode }})</h3>
      <div class="cards">
        <Card v-for="(s, i) in deck.confirmed" :key="i">
          <template #content>
            <div class="two-col">
              <div><strong>Original</strong><p>{{ s.content || '—' }}</p></div>
              <div><strong>Rewritten</strong><p>{{ deck.rewriteSlides[i]?.content || '—' }}</p></div>
            </div>
            <div class="row"><ToggleSwitch v-model="deck.rewriteAccepts[i]" /><span>Use rewritten</span></div>
          </template>
        </Card>
      </div>
    </section>

    <!-- Framework picker -->
    <section class="framework">
      <div class="row">
        <div class="field">
          <label>IA framework</label>
          <Select v-model="deck.framework" :options="FRAMEWORKS" />
        </div>
        <Button :label="deck.structured.length ? '↻ Re-structure' : 'Structure deck →'"
          :loading="deck.isBusy('structure')" @click="deck.structureDeck()" />
      </div>
      <Message v-if="deck.rewriteError" severity="warn" :closable="false">{{ deck.rewriteError }}</Message>
    </section>

    <!-- Restructured preview -->
    <section v-if="deck.structured.length" class="preview">
      <h3>Restructured — {{ deck.structured.length }} slides</h3>
      <div class="cards">
        <Card v-for="(s, i) in deck.structured" :key="i">
          <template #content>
            <div class="slide-num">Slide {{ i + 1 }}</div>
            <div class="assertion">{{ s.assertion || s.title }}</div>
            <ul><li v-for="(p, j) in s.key_points" :key="j">{{ p }}</li></ul>
          </template>
        </Card>
      </div>
      <div class="row end">
        <Button label="Design slides →" @click="deck.setTab('design')" />
      </div>
    </section>
  </div>
</template>

<style scoped>
.structure { max-width: 1000px; margin: 0 auto; display: flex; flex-direction: column; gap: 1.5rem; padding-bottom: 2rem; }
.head h2 { margin: 0 0 0.25rem; }
.muted { color: var(--p-text-muted-color, #6b7280); }
.row { display: flex; gap: 1rem; align-items: flex-end; flex-wrap: wrap; }
.row.end { justify-content: flex-end; align-items: center; }
.field { display: flex; flex-direction: column; gap: 0.35rem; min-width: 240px; }
.field label { font-weight: 600; font-size: 0.85rem; }
.cards { display: flex; flex-direction: column; gap: 0.75rem; }
.two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
.slide-num { color: #6b7280; font-size: 0.8rem; }
.assertion { font-family: Arial, sans-serif; font-weight: 600; font-size: 1.1rem; margin: 0.25rem 0 0.5rem; }
</style>

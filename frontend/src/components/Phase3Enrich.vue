<script setup lang="ts">
import { computed } from 'vue'
import { useDeck } from '../stores/deck'
import { optionLabel } from '../types'
import SlideBriefPanel from './SlideBriefPanel.vue'
import Button from 'primevue/button'
import Message from 'primevue/message'
import Card from 'primevue/card'
import Accordion from 'primevue/accordion'
import AccordionPanel from 'primevue/accordionpanel'
import AccordionHeader from 'primevue/accordionheader'
import AccordionContent from 'primevue/accordioncontent'

const deck = useDeck()
const total = computed(() => deck.briefs.length)
const remaining = computed(() => total.value - deck.generatedCount)

function status(i: number): string {
  const b = deck.briefs[i]
  if (!b.options.length) return '○ not generated'
  return b.selected_index != null ? `✓ ${optionLabel(b.options[b.selected_index])}` : '● pick an approach'
}
</script>

<template>
  <section class="phase">
    <div class="phase-title">Phase 3 — Per-Slide Enrichment</div>

    <div class="row" style="align-items: center">
      <p class="muted grow" style="margin: 0">
        <strong>{{ deck.generatedCount }} of {{ total }} slides generated</strong> —
        open a slide, generate options, pick an approach, then export.
      </p>
      <Button v-if="remaining > 0" :label="`✨ Generate all (${remaining} left)`"
        :loading="deck.busy" @click="deck.generateAll()" />
    </div>

    <Message v-if="deck.lastGen != null && deck.briefs[deck.lastGen]?.options.length"
      severity="success" :closable="false">
      ✨ Slide {{ deck.lastGen + 1 }} just generated — highlighted below.
    </Message>

    <div class="stack">
      <template v-for="(b, i) in deck.briefs" :key="i">
        <!-- Just-generated slide renders expanded + highlighted -->
        <Card v-if="i === deck.lastGen && b.options.length" class="just-generated">
          <template #title>
            <span class="slide-num">Slide {{ i + 1 }} / {{ total }}</span> — {{ b.slide.title }}
            <span class="muted"> · {{ status(i) }}</span>
          </template>
          <template #content><SlideBriefPanel :index="i" /></template>
        </Card>

        <Accordion v-else>
          <AccordionPanel :value="String(i)">
            <AccordionHeader>
              <span class="slide-num">Slide {{ i + 1 }} / {{ total }}</span>&nbsp;— {{ b.slide.title }}
              <span class="muted">&nbsp;· {{ status(i) }}</span>
            </AccordionHeader>
            <AccordionContent><SlideBriefPanel :index="i" /></AccordionContent>
          </AccordionPanel>
        </Accordion>
      </template>
    </div>
  </section>
</template>

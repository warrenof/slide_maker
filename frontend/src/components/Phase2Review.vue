<script setup lang="ts">
import { computed } from 'vue'
import { useDeck } from '../stores/deck'
import Button from 'primevue/button'
import Card from 'primevue/card'
import Message from 'primevue/message'
import ToggleSwitch from 'primevue/toggleswitch'

const deck = useDeck()

const borderColor: Record<string, string> = { high: '#dc2626', medium: '#d97706', low: '#2563eb' }
function border(priority: string) {
  return `4px solid ${borderColor[priority] || '#9ca3af'}`
}

const canProceed = computed(() => !!deck.review)
</script>

<template>
  <section class="phase">
    <div class="phase-title">Phase 2 — Flow Review</div>

    <div class="row" style="align-items: center">
      <Button :label="deck.review ? '↻ Re-run flow review' : 'Run flow review'" outlined
        :loading="deck.isBusy('review')" @click="deck.runReview()" />
      <span class="muted">Reviews the full deck as critic + audience member.</span>
    </div>

    <Message v-if="deck.reviewError" severity="error" :closable="false" style="margin-top: 1rem">
      Review failed: {{ deck.reviewError }}
    </Message>

    <template v-if="deck.review">
      <h3 style="margin-bottom: 0.25rem">
        Overall feedback · Audience fit: {{ deck.review.audience_fit_score ?? '?' }}/10
      </h3>
      <p>{{ deck.review.overall_feedback }}</p>

      <h3 v-if="deck.review.per_slide.length">Per-slide suggestions</h3>
      <div class="stack">
        <Card v-for="(item, i) in deck.review.per_slide" :key="i"
          :style="{ borderLeft: border(item.priority) }">
          <template #content>
            <div>
              <strong>Slide {{ item.index + 1 }}</strong>
              <span class="muted"> [{{ (item.priority || 'medium').toUpperCase() }}]</span>: {{ item.issue }}
            </div>
            <div style="margin: 0.35rem 0"><em>Suggestion:</em> {{ item.suggestion }}</div>
            <div class="row" style="align-items: center">
              <ToggleSwitch v-model="deck.reviewAccepts[i]" />
              <span>Accept this suggestion</span>
            </div>
            <div v-if="deck.isSplittable(item)" class="row" style="align-items: center; margin-top: 0.35rem">
              <ToggleSwitch v-model="deck.reviewSplits[i]" />
              <span>➕ Split this slide into two</span>
            </div>
          </template>
        </Card>
      </div>

      <div class="row" style="margin-top: 1rem">
        <div class="spacer" />
        <Button label="Proceed to enrichment →" :disabled="!canProceed"
          :loading="deck.isBusy('proceed')" @click="deck.proceedToEnrich()" />
      </div>
    </template>
  </section>
</template>

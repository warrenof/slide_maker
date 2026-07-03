<script setup lang="ts">
import { useDeck } from '../stores/deck'
import Card from 'primevue/card'
import ToggleSwitch from 'primevue/toggleswitch'
import Message from 'primevue/message'
import Button from 'primevue/button'

const deck = useDeck()
</script>

<template>
  <section class="phase">
    <div class="phase-title">Phase 1.5 — Content Rewrite ({{ deck.applied.content_mode }})</div>

    <Message v-if="deck.rewriteError" severity="error" :closable="false">
      Rewrite failed (keeping originals): {{ deck.rewriteError }}
    </Message>

    <div v-if="!deck.rewriteDone && !deck.rewriteError" class="muted">
      <Button label="Run rewrite" text :loading="deck.isBusy('rewrite')" @click="deck.runRewrite()" /> or wait — it runs automatically on confirm.
    </div>

    <template v-if="deck.rewriteDone">
      <p class="muted">Compare original vs rewritten and accept or reject each, then continue to review.</p>
      <div class="stack">
        <Card v-for="(s, i) in deck.confirmed" :key="i">
          <template #title>
            <span class="slide-num">Slide {{ i + 1 }}:</span> {{ s.title }}
          </template>
          <template #content>
            <div class="two-col">
              <div>
                <strong>Original</strong>
                <p style="white-space: pre-wrap">{{ s.content || '(empty)' }}</p>
              </div>
              <div>
                <strong>Rewritten</strong>
                <p style="white-space: pre-wrap">{{ deck.rewriteSlides[i]?.content || '(no rewrite returned)' }}</p>
              </div>
            </div>
            <div class="row" style="align-items: center; margin-top: 0.5rem">
              <ToggleSwitch v-model="deck.rewriteAccepts[i]" />
              <span>Use rewritten version</span>
            </div>
          </template>
        </Card>
      </div>
    </template>
  </section>
</template>

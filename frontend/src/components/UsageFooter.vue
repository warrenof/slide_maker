<script setup lang="ts">
import { computed } from 'vue'
import { useDeck } from '../stores/deck'

const deck = useDeck()
const u = computed(() => deck.usage)
const cost = computed(() => (u.value.cost ? `$${u.value.cost.toFixed(4)}` : 'n/a'))
</script>

<template>
  <div v-if="u.calls" class="sticky-footer">
    <strong>Session usage</strong> · {{ u.calls }} API calls ·
    {{ u.prompt_tokens.toLocaleString() }} in / {{ u.completion_tokens.toLocaleString() }} out tokens ·
    estimated cost {{ cost }}
    <span v-if="deck.busy" style="margin-left: 1rem" class="muted">· {{ deck.busyLabel }}</span>
  </div>
</template>

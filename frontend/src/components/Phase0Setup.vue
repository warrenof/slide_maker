<script setup lang="ts">
import { computed } from 'vue'
import { useDeck } from '../stores/deck'
import InputText from 'primevue/inputtext'
import Textarea from 'primevue/textarea'
import Select from 'primevue/select'
import Button from 'primevue/button'
import Message from 'primevue/message'
import Fieldset from 'primevue/fieldset'

defineProps<{ embedded?: boolean }>()
const deck = useDeck()

const audiences = ['experts', 'generalists', 'laypeople', 'children (ELI5)']
const contentModes = ['keep', 'amend', 'rewrite']
const formatModes = ['Minimal Text', 'Quick Read', 'Self Explanatory']
const ratios = ['16:9', '4:3']

const modelsNote = computed(() =>
  deck.modelsCount
    ? `${deck.modelsCount} models loaded from OpenRouter.`
    : 'Using built-in model list (OpenRouter catalogue unavailable).',
)

function clearAll() {
  if (confirm('Clear all slides, options and settings and start a new deck?')) deck.clearAll()
}
</script>

<template>
  <section class="phase">
    <div v-if="!embedded" class="phase-title">Setup</div>

    <Message v-if="deck.keyPresent" severity="success" :closable="false">
      OPENROUTER_API_KEY detected.
    </Message>
    <Message v-else severity="error" :closable="false">
      OPENROUTER_API_KEY is not set — add it to your .env and restart the server.
    </Message>
    <p class="muted" style="margin: 0.5rem 0">{{ modelsNote }}</p>

    <div class="stack">
      <div class="field">
        <label>Project name</label>
        <InputText v-model="deck.settings.project_name" placeholder="e.g. Series A pitch" />
      </div>
      <div class="field">
        <label>Deck context (who, what, why)</label>
        <Textarea v-model="deck.settings.context" rows="3" auto-resize
          placeholder="e.g. A 10-slide pitch for Series A investors explaining our B2B SaaS product" />
      </div>
      <div class="row">
        <div class="field">
          <label>Target audience</label>
          <Select v-model="deck.settings.target" :options="audiences" />
        </div>
        <div class="field">
          <label>Content approach</label>
          <Select v-model="deck.settings.content_mode" :options="contentModes" />
        </div>
        <div class="field">
          <label>Slide format</label>
          <Select v-model="deck.settings.format_mode" :options="formatModes" />
        </div>
        <div class="field">
          <label>Slide ratio</label>
          <Select v-model="deck.settings.aspect_ratio" :options="ratios" />
        </div>
      </div>

      <Fieldset legend="⚙ Advanced: Model configuration" :toggleable="true" :collapsed="true">
        <div class="row">
          <div class="field">
            <label>Review model (Phase 2)</label>
            <Select v-model="deck.settings.review_model" :options="deck.chatModels" filter />
          </div>
          <div class="field">
            <label>Options model (Phase 3 default)</label>
            <Select v-model="deck.settings.options_model" :options="deck.chatModels" filter />
          </div>
          <div class="field">
            <label>Image model (Cartoon default)</label>
            <Select v-model="deck.settings.image_model" :options="deck.imageModels" filter />
          </div>
        </div>
      </Fieldset>

      <Message v-if="deck.dirty" severity="warn" :closable="false">
        Unsaved setting changes — press <strong>Apply settings</strong> to commit them.
      </Message>

      <div class="row" style="align-items: center">
        <Button label="✓ Apply settings" @click="deck.applySettings()" />
        <div class="spacer" />
        <Button label="🗑 Clear all / New deck" severity="danger" outlined @click="clearAll" />
      </div>
    </div>
  </section>
</template>

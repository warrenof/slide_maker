<script setup lang="ts">
import { ref } from 'vue'
import { marked } from 'marked'
import { useDeck } from '../stores/deck'
import Button from 'primevue/button'
import Message from 'primevue/message'
import SelectButton from 'primevue/selectbutton'

const deck = useDeck()
const markdown = ref('')
const html = ref('')
const format = ref<'Markdown' | 'PPTX' | 'HTML' | 'JSON'>('Markdown')
const formats = ['Markdown', 'PPTX', 'HTML', 'JSON']

function download(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

async function generate() {
  if (format.value === 'Markdown') {
    const res = await deck.compile()
    markdown.value = res.markdown
    html.value = await marked.parse(res.markdown)
    download(new Blob([res.markdown], { type: 'text/markdown' }), res.filename)
    return
  }
  const fmt = format.value.toLowerCase() as 'pptx' | 'html' | 'json'
  const res = await deck.exportDeck(fmt)
  if (res) download(res.blob, res.filename)
}
</script>

<template>
  <section class="phase">
    <div class="phase-title">Phase 4 — Export</div>

    <div class="row" style="align-items: center">
      <SelectButton v-model="format" :options="formats" :allow-empty="false" />
      <Button :label="`Export ${format} →`" :loading="deck.busy" @click="generate" />
    </div>
    <p class="muted" style="margin-top: 0.5rem">
      PPTX &amp; HTML rasterise each chosen visual in your browser and embed it; Markdown is the
      self-contained build spec; JSON is the structured final selection.
    </p>

    <template v-if="markdown && format === 'Markdown'">
      <Message severity="success" :closable="false" style="margin: 1rem 0">
        Markdown downloaded — preview below.
      </Message>
      <!-- eslint-disable-next-line vue/no-v-html -->
      <div class="markdown-preview" v-html="html" />
    </template>
  </section>
</template>

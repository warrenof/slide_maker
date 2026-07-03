<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useDeck } from '../stores/deck'
import { optionLabel, ELEMENT_KINDS } from '../types'
import SlideThumbnailList from './SlideThumbnailList.vue'
import SlideCanvas from './SlideCanvas.vue'
import Button from 'primevue/button'
import Select from 'primevue/select'
import InputText from 'primevue/inputtext'
import Textarea from 'primevue/textarea'
import Fieldset from 'primevue/fieldset'
import Tabs from 'primevue/tabs'
import TabList from 'primevue/tablist'
import Tab from 'primevue/tab'

const deck = useDeck()
const sel = ref(0)
const steer = ref('')
const brief = computed(() => deck.briefs[sel.value] || null)
const selOpt = computed(() => (brief.value && brief.value.selected_index != null)
  ? brief.value.options[brief.value.selected_index] : null)
const overflowPct = computed(() => deck.overflow[sel.value] ?? 100)

watch(sel, () => { steer.value = '' })

function onOverflow(pct: number) { deck.setOverflow(sel.value, pct) }
function pickTab(v: string | number) { if (brief.value) brief.value.selected_index = Number(v) }
</script>

<template>
  <div class="design">
    <aside class="rail"><SlideThumbnailList mode="design" :selected="sel" @select="sel = $event" /></aside>

    <main v-if="brief" class="focus">
      <div class="focus-head">
        <h2>Slide {{ sel + 1 }} of {{ deck.briefs.length }}</h2>
        <span class="muted">· {{ deck.generatedCount }}/{{ deck.briefs.length }} designed</span>
        <div class="spacer" />
        <Button v-if="deck.generatedCount < deck.briefs.length" label="✨ Generate all"
          size="small" :loading="deck.busy" @click="deck.generateAll()" />
      </div>

      <p class="assertion">{{ brief.slide.assertion || brief.slide.title }}</p>

      <!-- Not generated yet -->
      <div v-if="!brief.options.length" class="generate">
        <Button label="✨ Compose this slide" :loading="deck.isBusy(`options:${sel}`)"
          @click="deck.generateOption(sel)" />
        <p class="muted">Generates one composed layout; use Refine to add alternatives.</p>
      </div>

      <!-- Generated: canvas + option tabs -->
      <template v-else>
        <Tabs :value="String(brief.selected_index ?? 0)" @update:value="pickTab">
          <TabList>
            <Tab v-for="(o, j) in brief.options" :key="j" :value="String(j)">{{ optionLabel(o) }}</Tab>
          </TabList>
        </Tabs>

        <div class="canvas-wrap">
          <SlideCanvas :option="selOpt" :ratio="deck.applied.aspect_ratio" @overflow="onOverflow" />
        </div>

        <div class="row">
          <Button v-if="overflowPct < 98" label="⤢ Reformat to fit" severity="warn" size="small"
            :loading="deck.isBusy(`reformat:${sel}`)" @click="deck.reformatOption(sel)" />
          <div class="spacer" />
          <InputText v-model="steer" placeholder="Refine: e.g. use a timeline, add a metric" class="steer" />
          <Button label="↻ Refine (new option)" :loading="deck.isBusy(`options:${sel}`)"
            @click="deck.refineOption(sel, steer)" />
        </div>

        <!-- Element editor -->
        <Fieldset v-if="selOpt" legend="✏ Edit elements" :toggleable="true" :collapsed="true">
          <div class="els">
            <div v-for="(el, k) in selOpt.elements" :key="k" class="el-edit">
              <div class="el-kind">
                <Select v-model="el.kind" :options="ELEMENT_KINDS" />
              </div>
              <div class="el-fields">
                <template v-if="el.kind === 'assertion' || el.kind === 'paragraph'">
                  <Textarea v-model="el.text" rows="2" auto-resize placeholder="text" />
                </template>
                <template v-else-if="el.kind === 'bullets'">
                  <Textarea :model-value="(el.items || []).join('\n')" rows="3" auto-resize
                    placeholder="one bullet per line"
                    @update:model-value="el.items = String($event).split('\n').filter(Boolean)" />
                </template>
                <template v-else-if="el.kind === 'metric'">
                  <InputText v-model="el.value" placeholder="value e.g. 42%" />
                  <InputText v-model="el.label" placeholder="label" />
                </template>
                <template v-else-if="el.kind === 'quote'">
                  <Textarea v-model="el.text" rows="2" auto-resize placeholder="quote" />
                  <InputText v-model="el.attribution" placeholder="attribution" />
                </template>
                <template v-else-if="el.kind === 'chart' || el.kind === 'diagram'">
                  <Textarea v-model="el.spec" rows="4" auto-resize
                    :placeholder="el.kind === 'chart' ? 'Plotly figure JSON' : 'Mermaid source'"
                    style="font-family: monospace" />
                </template>
                <template v-else-if="el.kind === 'image'">
                  <Textarea v-model="el.image_prompt" rows="2" auto-resize placeholder="image prompt" />
                  <Button label="Generate image" size="small"
                    :loading="deck.isBusy(`image:${sel}:${k}`)"
                    @click="deck.generateImage(sel, k, el.image_prompt || '')" />
                </template>
              </div>
            </div>
          </div>
        </Fieldset>

        <Fieldset legend="⚙ This slide's model" :toggleable="true" :collapsed="true">
          <div class="row">
            <Select v-model="brief.options_model" :options="deck.chatModels" filter show-clear
              :placeholder="deck.applied.options_model" />
            <Select v-model="brief.image_model" :options="deck.imageModels" filter show-clear
              :placeholder="deck.applied.image_model" />
          </div>
        </Fieldset>
      </template>
    </main>
  </div>
</template>

<style scoped>
.design { display: grid; grid-template-columns: 200px 1fr; gap: 1.5rem; height: 100%; }
.rail { border-right: 1px solid var(--p-content-border-color, #e5e7eb); min-height: 0; }
.focus { display: flex; flex-direction: column; gap: 1rem; overflow-y: auto; padding: 0.25rem 0.5rem 2rem; }
.focus-head { display: flex; align-items: center; gap: 0.5rem; }
.focus-head h2 { margin: 0; }
.assertion { font-family: Arial, sans-serif; font-weight: 600; font-size: 1.15rem; margin: 0; }
.generate { display: flex; flex-direction: column; gap: 0.5rem; align-items: flex-start; }
.canvas-wrap { max-width: 860px; }
.row { display: flex; gap: 0.75rem; align-items: center; flex-wrap: wrap; }
.spacer { flex: 1; }
.steer { min-width: 220px; }
.muted { color: var(--p-text-muted-color, #6b7280); }
.els { display: flex; flex-direction: column; gap: 0.75rem; }
.el-edit { display: grid; grid-template-columns: 130px 1fr; gap: 0.5rem; align-items: start; }
.el-fields { display: flex; flex-direction: column; gap: 0.35rem; }
</style>

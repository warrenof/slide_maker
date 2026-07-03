<script setup lang="ts">
import { ref, computed } from 'vue'
import { useDeck } from '../stores/deck'
import { optionLabel, OPTION_TYPES } from '../types'
import DiagramPreview from './DiagramPreview.vue'
import Button from 'primevue/button'
import Select from 'primevue/select'
import Textarea from 'primevue/textarea'
import InputText from 'primevue/inputtext'
import RadioButton from 'primevue/radiobutton'
import Fieldset from 'primevue/fieldset'
import Tabs from 'primevue/tabs'
import TabList from 'primevue/tablist'
import Tab from 'primevue/tab'
import TabPanels from 'primevue/tabpanels'
import TabPanel from 'primevue/tabpanel'

const props = defineProps<{ index: number }>()
const deck = useDeck()

const brief = computed(() => deck.briefs[props.index])
const steer = ref('')
const optSteer = ref<Record<number, string>>({})
const activeTab = ref('0')

const selectedOption = computed(() => {
  const b = brief.value
  return b.selected_index != null ? b.options[b.selected_index] : null
})
const cartoonOption = computed(() => brief.value.options.find((o) => o.type.toLowerCase() === 'cartoon'))

async function generate() {
  await deck.generateOptions(props.index, steer.value)
  activeTab.value = String(brief.value.selected_index ?? 0)
}
async function regenSlide() { await deck.generateOptions(props.index, steer.value) }
async function regenOption(j: number) {
  const type = brief.value.options[j].type
  await deck.regenerateOption(props.index, j, type, optSteer.value[j] || '')
}
async function genImage() {
  await deck.generateImage(props.index, cartoonOption.value?.image_prompt || '')
}
</script>

<template>
  <div class="stack">
    <p class="muted" style="margin: 0">
      <strong>Content:</strong> {{ brief.slide.content.slice(0, 300) }}{{ brief.slide.content.length > 300 ? '…' : '' }}
    </p>

    <!-- Not yet generated -->
    <template v-if="!brief.options.length">
      <div class="field">
        <label>Options model (this slide)</label>
        <Select v-model="brief.options_model" :options="deck.chatModels" filter
          :placeholder="deck.applied.options_model" show-clear />
      </div>
      <div class="field">
        <label>Steer generation (optional)</label>
        <InputText v-model="steer" placeholder="e.g. use a timeline / make it more visual" />
      </div>
      <Button label="✨ Generate options" :loading="deck.isBusy(`options:${index}`)" @click="generate" />
    </template>

    <!-- Generated -->
    <template v-else>
      <Tabs v-model:value="activeTab">
        <TabList>
          <Tab v-for="(o, j) in brief.options" :key="j" :value="String(j)">{{ optionLabel(o) }}</Tab>
        </TabList>
        <TabPanels>
          <TabPanel v-for="(o, j) in brief.options" :key="j" :value="String(j)">
            <div class="stack">
              <p style="margin: 0">{{ o.description }}</p>
              <DiagramPreview :type="o.type" :spec="o.spec" :image-data="brief.image_data" :ratio="deck.applied.aspect_ratio" />

              <Fieldset v-if="o.type.toLowerCase() !== 'cartoon'" legend="✏ Edit spec" :toggleable="true" :collapsed="true">
                <Textarea v-model="o.spec" rows="6" auto-resize style="width: 100%; font-family: monospace" />
              </Fieldset>
              <p v-else class="muted">Edit the image prompt in the <strong>Cartoon image</strong> box below.</p>

              <Fieldset legend="🔄 Change type &amp; regenerate this option" :toggleable="true" :collapsed="true">
                <div class="row" style="align-items: flex-end">
                  <div class="field">
                    <label>Type</label>
                    <Select v-model="o.type" :options="OPTION_TYPES" />
                  </div>
                  <div class="field grow">
                    <label>Steer (optional)</label>
                    <InputText v-model="optSteer[j]" placeholder="optional direction" />
                  </div>
                  <Button label="↻ Regenerate this option"
                    :loading="deck.isBusy(`option:${index}:${j}`)" @click="regenOption(j)" />
                </div>
              </Fieldset>
            </div>
          </TabPanel>
        </TabPanels>
      </Tabs>

      <div>
        <strong>Selected approach (exported):</strong>
        <div class="stack" style="gap: 0.35rem; margin-top: 0.35rem">
          <label v-for="(o, j) in brief.options" :key="j" class="row" style="align-items: center; gap: 0.5rem">
            <RadioButton v-model="brief.selected_index" :value="j" :input-id="`opt-${index}-${j}`" />
            <span>{{ optionLabel(o) }}</span>
          </label>
        </div>
      </div>

      <div class="field">
        <label>Refined brief (edit or leave as-is)</label>
        <Textarea v-model="brief.refined_description" rows="3" auto-resize
          :placeholder="selectedOption?.description || ''" />
      </div>

      <!-- Cartoon image section -->
      <Fieldset v-if="cartoonOption" legend="🖼 Cartoon image" :toggleable="true"
        :collapsed="selectedOption?.type.toLowerCase() !== 'cartoon'">
        <div class="stack">
          <div class="field">
            <label>Image generation prompt (editable)</label>
            <Textarea v-model="cartoonOption.image_prompt" rows="3" auto-resize />
          </div>
          <div class="field">
            <label>Image model (this slide)</label>
            <Select v-model="brief.image_model" :options="deck.imageModels" filter
              :placeholder="deck.applied.image_model" show-clear />
          </div>
          <Button label="Generate cartoon image" :loading="deck.isBusy(`image:${index}`)" @click="genImage" />
          <img v-if="brief.image_data" :src="brief.image_data" alt="Generated image"
            style="max-width: 100%; border-radius: 8px" />
          <p v-else class="muted">No image yet — edit the prompt and press Generate cartoon image.</p>
        </div>
      </Fieldset>

      <Fieldset legend="↻ Regenerate this slide's options" :toggleable="true" :collapsed="true">
        <div class="stack">
          <div class="field">
            <label>Options model (this slide)</label>
            <Select v-model="brief.options_model" :options="deck.chatModels" filter
              :placeholder="deck.applied.options_model" show-clear />
          </div>
          <div class="field">
            <label>Steer regeneration (optional)</label>
            <InputText v-model="steer" placeholder="e.g. use a timeline / make it more visual" />
          </div>
          <Button label="↻ Regenerate options" outlined
            :loading="deck.isBusy(`options:${index}`)" @click="regenSlide" />
        </div>
      </Fieldset>
    </template>
  </div>
</template>

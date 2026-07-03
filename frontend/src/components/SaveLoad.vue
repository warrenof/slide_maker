<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useDeck } from '../stores/deck'
import Button from 'primevue/button'
import Message from 'primevue/message'
import FileUpload from 'primevue/fileupload'
import Select from 'primevue/select'

const deck = useDeck()
const note = ref('')
const chosen = ref<string>('')

onMounted(() => deck.refreshProjects())

function save() {
  const snap = deck.snapshot()
  const blob = new Blob([JSON.stringify(snap, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  const slug = (deck.applied.project_name || 'slide').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
  a.download = `${slug || 'slide'}_project.json`
  a.click()
  URL.revokeObjectURL(url)
}

function load(e: { files: File[] }) {
  const file = e.files?.[0]
  if (!file) return
  const reader = new FileReader()
  reader.onload = () => {
    try {
      deck.hydrate(JSON.parse(String(reader.result)))
      note.value = 'Project loaded.'
    } catch (err) {
      note.value = `Load failed: ${err}`
    }
  }
  reader.readAsText(file)
}

async function restore() {
  note.value = (await deck.restoreAutosave()) ? 'Restored last autosave.' : 'No autosave file found.'
}

async function openProject() {
  if (!chosen.value) return
  await deck.loadProject(chosen.value)
  note.value = `Loaded project "${chosen.value}".`
}
async function removeProject() {
  if (!chosen.value) return
  await deck.deleteProject(chosen.value)
  note.value = `Deleted project "${chosen.value}".`
  chosen.value = ''
}
</script>

<template>
  <section class="phase">
    <div class="phase-title">Projects</div>

    <div class="row" style="align-items: center">
      <Select v-model="chosen" :options="deck.projects" option-label="project_name"
        option-value="project_name" placeholder="Switch to a saved project…" class="grow"
        :empty-message="'No saved projects yet'" @before-show="deck.refreshProjects()">
        <template #option="{ option }">
          {{ option.project_name }} <span class="muted">· {{ option.slides }} slides</span>
        </template>
      </Select>
      <Button label="Open" outlined :disabled="!chosen" @click="openProject" />
      <Button icon="pi pi-trash" severity="danger" text :disabled="!chosen" @click="removeProject" />
    </div>

    <div class="row" style="align-items: center; margin-top: 1rem">
      <Button label="💾 Save project (.json)" outlined :disabled="!deck.briefs.length" @click="save" />
      <FileUpload mode="basic" :auto="false" custom-upload choose-label="Load project (.json)"
        accept=".json" @select="load" />
      <Button label="♻ Restore last autosave" outlined @click="restore" />
    </div>
    <Message v-if="note" severity="info" :closable="false" style="margin-top: 0.75rem">{{ note }}</Message>
  </section>
</template>

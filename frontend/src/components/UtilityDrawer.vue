<script setup lang="ts">
import { useDeck } from '../stores/deck'
import Drawer from 'primevue/drawer'
import Phase0Setup from './Phase0Setup.vue'
import SaveLoad from './SaveLoad.vue'
import ExportPanel from './ExportPanel.vue'

const deck = useDeck()
</script>

<template>
  <Drawer v-model:visible="deck.drawerOpen" position="right" header="Project" class="utility-drawer"
    :style="{ width: '440px' }">
    <div class="drawer-body">
      <section>
        <h3 class="sec-title">Export</h3>
        <ExportPanel />
      </section>
      <section>
        <h3 class="sec-title">Settings</h3>
        <Phase0Setup :embedded="true" />
      </section>
      <section>
        <h3 class="sec-title">Save / Load</h3>
        <SaveLoad />
      </section>
    </div>
  </Drawer>
</template>

<style scoped>
.drawer-body { display: flex; flex-direction: column; gap: 1.75rem; }
.sec-title { margin: 0 0 0.75rem; font-size: 1rem; border-bottom: 1px solid var(--p-content-border-color, #e5e7eb); padding-bottom: 0.35rem; }
</style>

<script setup lang="ts">
import ChartEl from './ChartEl.vue'
import DiagramEl from './DiagramEl.vue'
import type { SlideElement } from '../../types'

defineProps<{ element: SlideElement; ratio: string }>()
</script>

<template>
  <div class="el" :class="`el-${element.kind}`">
    <h2 v-if="element.kind === 'assertion'" class="el-assertion">{{ element.text }}</h2>

    <p v-else-if="element.kind === 'paragraph'" class="el-paragraph">{{ element.text }}</p>

    <ul v-else-if="element.kind === 'bullets'" class="el-bullets">
      <li v-for="(it, i) in element.items" :key="i">{{ it }}</li>
    </ul>

    <div v-else-if="element.kind === 'metric'" class="el-metric">
      <div class="metric-value">{{ element.value }}</div>
      <div class="metric-label">{{ element.label }}</div>
    </div>

    <blockquote v-else-if="element.kind === 'quote'" class="el-quote">
      <p>{{ element.text }}</p>
      <cite v-if="element.attribution">— {{ element.attribution }}</cite>
    </blockquote>

    <ChartEl v-else-if="element.kind === 'chart'" :element="element" :ratio="ratio" />

    <DiagramEl v-else-if="element.kind === 'diagram'" :element="element" :ratio="ratio" />

    <img v-else-if="element.kind === 'image' && element.image_data" class="el-image"
      :src="element.image_data" alt="" />
    <div v-else-if="element.kind === 'image'" class="el-placeholder">Image not generated</div>

    <!-- Fallback for any unexpected kind (server normalises, but be safe). -->
    <p v-else class="el-paragraph">{{ element.text || element.label || element.value }}</p>
  </div>
</template>

<style scoped>
.el { min-width: 0; }
.el-assertion { font-family: Arial, Helvetica, sans-serif; font-size: 1.5rem; line-height: 1.25; margin: 0; color: #1a1a1a; }
.el-paragraph { font-family: Georgia, serif; line-height: 1.5; margin: 0; color: #1a1a1a; }
.el-bullets { font-family: Georgia, serif; line-height: 1.5; margin: 0; padding-left: 1.2rem; }
.el-bullets li { margin: 0.15rem 0; }
.el-metric { text-align: center; }
.metric-value { font-family: Arial, Helvetica, sans-serif; font-size: 3rem; font-weight: 700; color: #1a1a1a; line-height: 1; }
.metric-label { font-family: Georgia, serif; color: #666; margin-top: 0.25rem; }
.el-quote { font-family: Georgia, serif; font-style: italic; border-left: 3px solid #bbb; margin: 0; padding-left: 0.75rem; color: #1a1a1a; }
.el-quote cite { display: block; font-style: normal; font-size: 0.85rem; color: #666; margin-top: 0.35rem; }
.el-chart, .el-diagram { width: 100%; height: 100%; }
.el-image { max-width: 100%; max-height: 100%; object-fit: contain; filter: grayscale(100%); }
.el-placeholder { color: #999; font-style: italic; border: 1px dashed #ccc; padding: 1rem; text-align: center; }
.el-chart { min-height: 0; }
</style>

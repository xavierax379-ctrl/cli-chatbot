<script setup>
defineProps({
  steps: { type: Array, default: () => [] },
  sources: { type: Array, default: () => [] },
})
</script>

<template>
  <div v-if="steps.length || sources.length" class="panel">
    <p v-for="(step, index) in steps" :key="`step-${index}`" class="step">
      已搜索：{{ step.query }}（{{ step.count }} 条结果）
    </p>

    <ul v-if="sources.length" class="sources">
      <li v-for="source in sources" :key="source.url">
        <a :href="source.url" target="_blank" rel="noopener">
          {{ source.title || source.url }}
        </a>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.panel {
  padding: 10px 18px;
  border-top: 1px dashed #e5e7eb;
  background: #fbfbfd;
  font-size: 13px;
  color: #4b5563;
}

.step {
  margin: 0 0 4px;
}

.sources {
  margin: 4px 0 0;
  padding-left: 18px;
}

.sources li {
  margin-bottom: 2px;
}

.sources a {
  color: #4f46e5;
  text-decoration: none;
}

.sources a:hover {
  text-decoration: underline;
}
</style>

<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({
  steps: { type: Array, default: () => [] },
  sources: { type: Array, default: () => [] },
})

// 默认折叠：先让出聊天区，只保留搜索摘要；用户主动展开后才显示完整步骤和来源
const expanded = ref(false)

const stepCount = computed(() => props.steps.length)
const sourceCount = computed(() => props.sources.length)
const summary = computed(() => {
  if (stepCount.value) {
    return `已搜索 ${stepCount.value} 次 · ${sourceCount.value} 条来源`
  }
  return `${sourceCount.value} 条来源`
})

// 新一轮 Agent 请求/切换会话时 store 会清空 steps 和 sources，此时自动回到折叠态
watch(
  () => stepCount.value + sourceCount.value,
  (total) => {
    if (!total) expanded.value = false
  },
)
</script>

<template>
  <section v-if="stepCount || sourceCount" class="agent-steps" aria-label="Agent 搜索过程">
    <button
      class="toggle"
      type="button"
      :aria-expanded="expanded ? 'true' : 'false'"
      aria-controls="agent-search-body"
      :title="expanded ? '收起搜索步骤与来源' : '展开查看搜索步骤与来源'"
      @click="expanded = !expanded"
    >
      <span class="dot" aria-hidden="true"></span>
      <span class="label">搜索过程</span>
      <span class="summary">{{ summary }}</span>
      <span class="spacer" aria-hidden="true"></span>
      <span class="toggle-text">{{ expanded ? '收起' : '展开' }}</span>
      <span class="chevron" :class="{ open: expanded }" aria-hidden="true">▾</span>
    </button>

    <div v-show="expanded" id="agent-search-body" class="body">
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
  </section>
</template>

<style scoped>
.agent-steps {
  flex: none;
  border-top: 1px dashed #e5e7eb;
  background: #fbfbfd;
  font-size: 13px;
  color: #4b5563;
}

.toggle {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 18px;
  border: 0;
  background: transparent;
  color: #4b5563;
  font: inherit;
  font-size: 13px;
  text-align: left;
  cursor: pointer;
}

.toggle:hover {
  background: #f5f3ff;
}

.toggle:focus-visible {
  outline: 2px solid #8b5cf6;
  outline-offset: -2px;
}

.dot {
  flex: none;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #8b5cf6;
}

.label {
  flex: none;
  font-weight: 600;
  color: #5b21b6;
}

.summary {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: #6b7280;
}

.spacer {
  flex: 1;
}

.toggle-text {
  flex: none;
  color: #4f46e5;
  font-size: 12px;
}

.chevron {
  flex: none;
  color: #6366f1;
  font-size: 11px;
  line-height: 1;
  transition: transform 0.18s ease;
}

.chevron.open {
  transform: rotate(180deg);
}

.body {
  max-height: min(220px, 30vh);
  overflow-y: auto;
  overscroll-behavior: contain;
  padding: 2px 18px 10px;
  border-top: 1px solid #f1f0fb;
}

.step {
  margin: 7px 0;
  line-height: 1.55;
  overflow-wrap: anywhere;
}

.step:first-child {
  margin-top: 8px;
}

.sources {
  margin: 6px 0 0;
  padding-left: 18px;
}

.sources li {
  margin-bottom: 2px;
  line-height: 1.55;
}

.sources a {
  color: #4f46e5;
  text-decoration: none;
  overflow-wrap: anywhere;
}

.sources a:hover {
  text-decoration: underline;
}

@media (max-width: 600px) {
  .toggle {
    gap: 6px;
    padding: 9px 12px;
  }

  .body {
    max-height: min(220px, 30vh);
    padding: 2px 12px 10px;
  }
}
</style>

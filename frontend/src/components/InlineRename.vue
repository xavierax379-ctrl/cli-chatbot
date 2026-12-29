<script setup>
import { nextTick, onMounted, ref } from 'vue'

const props = defineProps({
  initial: { type: String, default: '' },
  placeholder: { type: String, default: '输入会话名称（留空恢复默认）' },
  compact: { type: Boolean, default: false },
})

const emit = defineEmits(['save', 'cancel'])

const text = ref(props.initial)
const input = ref(null)

onMounted(async () => {
  await nextTick()
  input.value?.focus()
  input.value?.select()
})

function save() {
  emit('save', text.value.trim())
}

function onKeydown(event) {
  // 中文输入法选词时的回车不提交
  if (event.isComposing) return
  if (event.key === 'Enter') {
    event.preventDefault()
    save()
  } else if (event.key === 'Escape') {
    event.preventDefault()
    emit('cancel')
  }
}
</script>

<template>
  <span class="rename" :class="{ compact }">
    <input
      ref="input"
      v-model="text"
      class="rename-input"
      type="text"
      maxlength="50"
      :placeholder="placeholder"
      aria-label="会话名称"
      @keydown="onKeydown"
    />
    <button class="action ok" type="button" title="保存名称" aria-label="保存名称" @click="save">
      {{ compact ? '✓' : '保存' }}
    </button>
    <button
      class="action cancel"
      type="button"
      title="取消重命名"
      aria-label="取消重命名"
      @click="$emit('cancel')"
    >
      {{ compact ? '✕' : '取消' }}
    </button>
  </span>
</template>

<style scoped>
.rename {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 4px;
}

.rename-input {
  flex: 1;
  min-width: 0;
  padding: 5px 8px;
  border: 1px solid #93c5fd;
  border-radius: 7px;
  background: #ffffff;
  color: #111827;
  font-size: 13px;
  outline: none;
}

.rename-input:focus {
  border-color: #2563eb;
  box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.15);
}

.action {
  flex: none;
  padding: 4px 8px;
  border: 1px solid #e5e7eb;
  border-radius: 7px;
  background: #ffffff;
  color: #4b5563;
  font-size: 12px;
  line-height: 1.4;
  cursor: pointer;
}

.action:hover {
  background: #f9fafb;
}

.ok {
  border-color: #bfdbfe;
  background: #eff6ff;
  color: #1d4ed8;
}

.ok:hover {
  background: #dbeafe;
}

.cancel:hover {
  border-color: #fecaca;
  background: #fef2f2;
  color: #b91c1c;
}

.compact .rename-input {
  padding: 4px 6px;
  font-size: 12px;
}

.compact .action {
  width: 24px;
  height: 24px;
  padding: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.compact .ok {
  font-size: 13px;
}

@media (max-width: 720px) {
  .compact .rename-input {
    min-width: 90px;
  }
}
</style>

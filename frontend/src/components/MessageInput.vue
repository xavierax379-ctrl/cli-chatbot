<script setup>
import { ref } from 'vue'

const props = defineProps({
  disabled: { type: Boolean, default: false },
  agent: { type: Boolean, default: false },
})

const emit = defineEmits(['send', 'stop', 'update:agent'])

const text = ref('')

function submit() {
  const value = text.value.trim()
  if (!value || props.disabled) return
  emit('send', value)
  text.value = ''
}
</script>

<template>
  <div class="input-area">
    <label class="agent-toggle">
      <input
        type="checkbox"
        :checked="agent"
        @change="emit('update:agent', $event.target.checked)"
      />
      <span>Agent 模式（可联网搜索，返回来源）</span>
    </label>

    <div class="composer">
      <textarea
        v-model="text"
        rows="2"
        placeholder="输入消息，Enter 发送，Shift+Enter 换行"
        @keydown.enter.exact.prevent="submit"
      ></textarea>

      <button v-if="disabled" class="btn stop" type="button" @click="emit('stop')">停止</button>
      <button v-else class="btn send" type="button" :disabled="!text.trim()" @click="submit">
        发送
      </button>
    </div>
  </div>
</template>

<style scoped>
.input-area {
  padding: 12px 16px 16px;
  border-top: 1px solid #e5e7eb;
  background: #ffffff;
}

.agent-toggle {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
  font-size: 13px;
  color: #4b5563;
  cursor: pointer;
  user-select: none;
}

.composer {
  display: flex;
  gap: 8px;
  align-items: flex-end;
}

textarea {
  flex: 1;
  resize: none;
  padding: 10px 12px;
  border: 1px solid #d1d5db;
  border-radius: 10px;
  font-size: 14px;
  line-height: 1.5;
  transition:
    border-color 0.15s ease,
    box-shadow 0.15s ease;
}

textarea:focus {
  outline: none;
  border-color: #6366f1;
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.15);
}

.btn {
  padding: 10px 18px;
  border: 0;
  border-radius: 10px;
  cursor: pointer;
  font-size: 14px;
  transition: opacity 0.15s ease;
}

.btn:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

.send {
  background: #2563eb;
  color: #ffffff;
}

.send:not(:disabled):hover {
  opacity: 0.9;
}

.stop {
  background: #fef2f2;
  color: #b91c1c;
  border: 1px solid #fecaca;
}

.stop:hover {
  background: #fee2e2;
}
</style>

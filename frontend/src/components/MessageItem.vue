<script setup>
const props = defineProps({
  message: { type: Object, required: true },
})

const isUser = props.message.role === 'user'
</script>

<template>
  <div class="row" :class="isUser ? 'user' : 'assistant'">
    <div class="bubble">
      <span v-if="message.content">{{ message.content }}</span>
      <span v-else class="placeholder">…</span>
    </div>
  </div>
</template>

<style scoped>
.row {
  display: flex;
  margin-bottom: 10px;
}

.row.user {
  justify-content: flex-end;
}

.row.assistant {
  justify-content: flex-start;
}

.bubble {
  max-width: 76%;
  padding: 10px 12px;
  border-radius: 12px;
  font-size: 14px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}

.user .bubble {
  background: #2563eb;
  color: #ffffff;
  border-bottom-right-radius: 4px;
}

.assistant .bubble {
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-bottom-left-radius: 4px;
}

.placeholder {
  color: #9ca3af;
}

@media (max-width: 600px) {
  .bubble {
    max-width: 88%;
  }
}
</style>

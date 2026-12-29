<script setup>
const props = defineProps({
  message: { type: Object, required: true },
})

defineEmits(['favorite'])

const isUser = props.message.role === 'user'
</script>

<template>
  <div
    class="row"
    :class="isUser ? 'user' : 'assistant'"
    :data-message-id="!isUser && message.id != null ? message.id : undefined"
  >
    <div class="stack">
      <div class="bubble">
        <span v-if="message.content">{{ message.content }}</span>
        <span v-else class="placeholder">…</span>
      </div>

      <button
        v-if="!isUser && message.id != null"
        class="favorite-btn"
        :class="{ active: message.favorite }"
        type="button"
        :title="message.favorite ? '取消收藏' : '收藏这条回答'"
        :aria-pressed="message.favorite ? 'true' : 'false'"
        @click="$emit('favorite', message)"
      >
        <span class="star" aria-hidden="true">{{ message.favorite ? '★' : '☆' }}</span>
        {{ message.favorite ? '已收藏' : '收藏' }}
      </button>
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

.stack {
  max-width: 76%;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 5px;
}

.row.user .stack {
  align-items: flex-end;
}

.bubble {
  max-width: 100%;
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

.favorite-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 9px;
  border: 1px solid #e5e7eb;
  border-radius: 999px;
  background: #ffffff;
  color: #6b7280;
  font-size: 12px;
  line-height: 1.5;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease;
}

.favorite-btn:hover {
  color: #b45309;
  border-color: #fcd34d;
  background: #fffbeb;
}

.favorite-btn.active {
  color: #b45309;
  border-color: #fcd34d;
  background: #fef3c7;
}

.favorite-btn .star {
  font-size: 14px;
  line-height: 1;
}

.row.flash .bubble {
  animation: favorite-flash 2.4s ease;
}

@keyframes favorite-flash {
  0%,
  28% {
    box-shadow: 0 0 0 4px rgba(251, 191, 36, 0.55);
  }
  100% {
    box-shadow: 0 0 0 0 rgba(251, 191, 36, 0);
  }
}

@media (max-width: 600px) {
  .stack {
    max-width: 88%;
  }
}
</style>

<script setup>
import { nextTick, ref, watch } from 'vue'

import MessageItem from '@/components/MessageItem.vue'

const props = defineProps({
  messages: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
})

defineEmits(['favorite'])

const box = ref(null)

function scrollToBottom() {
  nextTick(() => {
    if (box.value) box.value.scrollTop = box.value.scrollHeight
  })
}

watch(() => props.messages.length, scrollToBottom)
// 流式输出时内容在变，长度不变，也要跟着滚
watch(() => props.messages.map((m) => m.content).join('').length, scrollToBottom)

const showEmpty = () => props.messages.length === 0 && !props.loading
</script>

<template>
  <div ref="box" class="messages">
    <p v-if="showEmpty()" class="empty">还没有消息，发一条试试。</p>

    <MessageItem
      v-for="(message, index) in messages"
      :key="index"
      :message="message"
      @favorite="$emit('favorite', $event)"
    />

    <p v-if="loading" class="thinking">
      <span class="dots">●</span> 正在思考…
    </p>
  </div>
</template>

<style scoped>
.messages {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 16px 18px;
  background: #f9fafb;
}

.empty {
  margin: 32px 0;
  text-align: center;
  font-size: 14px;
  color: #9ca3af;
}

.thinking {
  margin: 6px 0 0;
  font-size: 13px;
  color: #6b7280;
}

.dots {
  color: #6366f1;
}
</style>

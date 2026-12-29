<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import AgentSteps from '@/components/AgentSteps.vue'
import MessageInput from '@/components/MessageInput.vue'
import MessageList from '@/components/MessageList.vue'
import SessionList from '@/components/SessionList.vue'
import { useChatStore } from '@/stores/chat'

const route = useRoute()
const router = useRouter()
const chat = useChatStore()

const agentMode = ref(false)

const sessionId = computed(() =>
  typeof route.params.sessionId === 'string' ? route.params.sessionId : '',
)
const highlightId = computed(() =>
  typeof route.query.message === 'string' ? route.query.message : '',
)

function findMessageEl(id) {
  return (
    [...document.querySelectorAll('[data-message-id]')].find(
      (el) => el.dataset.messageId === String(id),
    ) || null
  )
}

async function scrollToHighlight() {
  if (!highlightId.value) return
  await nextTick()
  const el = findMessageEl(highlightId.value)
  if (!el) return
  el.scrollIntoView({ behavior: 'smooth', block: 'center' })
  el.classList.add('flash')
  window.setTimeout(() => el.classList.remove('flash'), 2400)
}

async function loadRouteMessages() {
  if (!sessionId.value) return
  if (sessionId.value !== chat.activeId) {
    await chat.loadMessages(sessionId.value)
  }
  if (highlightId.value) await scrollToHighlight()
}

onMounted(async () => {
  await chat.loadSessions()
  chat.loadFavorites()
  if (sessionId.value) {
    await loadRouteMessages()
  } else if (chat.sessions.length) {
    await router.replace({ name: 'chat', params: { sessionId: chat.sessions[0].id } })
  }
})

// 切换 URL 里的会话或定位消息时，加载历史并高亮从收藏跳转过来的那条回答
watch([sessionId, highlightId], async ([id]) => {
  if (!id) return
  if (id !== chat.activeId) await chat.loadMessages(id)
  if (highlightId.value) await scrollToHighlight()
})

function selectSession(id) {
  router.push({ name: 'chat', params: { sessionId: id } })
}

async function createSession() {
  const id = await chat.createSession()
  if (id) await router.push({ name: 'chat', params: { sessionId: id } })
}

async function removeSession(id) {
  const ok = await chat.removeSession(id)
  if (ok && id === sessionId.value) {
    const next = chat.sessions[0]
    if (next) {
      // 删除当前会话后要主动加载下一个会话的历史，
      // 否则 activeId 已经是它，watch 会跳过加载，页面会空着
      await chat.loadMessages(next.id)
      await router.replace({ name: 'chat', params: { sessionId: next.id } })
    } else {
      await router.replace({ name: 'chat', params: {} })
    }
  }
}

async function send(text) {
  await chat.send(text, { useAgent: agentMode.value })
  // 还没选会话就直接发送时，store 会先创建会话再把 id 同步到 URL
  if (chat.activeId && chat.activeId !== sessionId.value) {
    router.replace({ name: 'chat', params: { sessionId: chat.activeId } })
  }
}

function toggleFavorite(message) {
  chat.toggleFavorite(message)
}
</script>

<template>
  <div class="chat-view">
    <SessionList
      :sessions="chat.sessions"
      :active-id="chat.activeId"
      :favorites-count="chat.favorites.length"
      @select="selectSession"
      @create="createSession"
      @remove="removeSession"
    />

    <section class="panel">
      <header class="panel-head">
        <h1>{{ chat.activeId || '新会话' }}</h1>
        <span class="mode" :class="{ agent: agentMode }">
          {{ agentMode ? 'Agent 模式' : '普通对话' }}
        </span>
      </header>

      <p v-if="chat.error" class="error">{{ chat.error }}</p>

      <MessageList
        :messages="chat.messages"
        :loading="chat.loading"
        @favorite="toggleFavorite"
      />
      <AgentSteps :steps="chat.steps" :sources="chat.sources" />

      <MessageInput
        v-model:agent="agentMode"
        :disabled="chat.loading"
        @send="send"
        @stop="chat.stop"
      />
    </section>
  </div>
</template>

<style scoped>
.chat-view {
  display: flex;
  height: calc(100vh - 57px);
  background: #f3f4f6;
}

.panel {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  background: #ffffff;
}

.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 18px;
  border-bottom: 1px solid #e5e7eb;
}

h1 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.mode {
  flex: none;
  padding: 2px 10px;
  border-radius: 999px;
  font-size: 12px;
  color: #4b5563;
  background: #f3f4f6;
}

.mode.agent {
  color: #5b21b6;
  background: #ede9fe;
}

.error {
  margin: 0;
  padding: 8px 18px;
  font-size: 13px;
  color: #b91c1c;
  background: #fef2f2;
  border-bottom: 1px solid #fecaca;
}

@media (max-width: 720px) {
  .chat-view {
    flex-direction: column;
    height: calc(100vh - 57px);
  }
}
</style>

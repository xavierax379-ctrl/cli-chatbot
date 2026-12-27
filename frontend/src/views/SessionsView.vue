<script setup>
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'

import { useChatStore } from '@/stores/chat'

const chat = useChatStore()
const router = useRouter()

onMounted(() => {
  if (!chat.sessions.length) chat.loadSessions()
})

function open(id) {
  router.push({ name: 'chat', params: { sessionId: id } })
}

async function create() {
  const id = await chat.createSession()
  if (id) router.push({ name: 'chat', params: { sessionId: id } })
}

async function remove(id) {
  if (confirm(`删除会话 ${id}？会话和里面的消息都会被删除，且无法恢复。`)) {
    await chat.removeSession(id)
  }
}
</script>

<template>
  <div class="sessions-view">
    <header class="head">
      <h1>会话管理</h1>
      <button class="btn primary" type="button" @click="create">＋ 新建会话</button>
    </header>

    <p v-if="chat.error" class="error">{{ chat.error }}</p>

    <ul v-if="chat.sessions.length" class="list">
      <li v-for="session in chat.sessions" :key="session.id">
        <button class="open" type="button" @click="open(session.id)">
          {{ session.id }}
        </button>
        <button class="remove" type="button" @click="remove(session.id)">删除</button>
      </li>
    </ul>

    <p v-else class="empty">暂无会话。点「＋ 新建会话」或去「聊天」页发一条消息。</p>

    <p class="hint">
      说明：新建的空会话也会立即保存，刷新后仍在；删除会话会连同消息一起删除。
      直接刷新 <code>/chat/xxx</code> 不会 404，后端对前端路由做了 SPA fallback。
    </p>
  </div>
</template>

<style scoped>
.sessions-view {
  max-width: 720px;
  margin: 0 auto;
  padding: 28px 20px 64px;
}

.head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 18px;
}

h1 {
  margin: 0;
  font-size: 22px;
}

.btn {
  padding: 8px 14px;
  border-radius: 9px;
  border: 1px solid transparent;
  cursor: pointer;
}

.primary {
  background: #2563eb;
  color: #fff;
}

.primary:hover {
  opacity: 0.9;
}

.error {
  padding: 8px 12px;
  border-radius: 9px;
  background: #fef2f2;
  color: #b91c1c;
  font-size: 13px;
}

.list {
  margin: 0;
  padding: 0;
  list-style: none;
  display: grid;
  gap: 8px;
}

.list li {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border: 1px solid #e5e7eb;
  border-radius: 10px;
  background: #fff;
}

.open {
  flex: 1;
  min-width: 0;
  padding: 4px 0;
  border: 0;
  background: transparent;
  text-align: left;
  color: #1d4ed8;
  cursor: pointer;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.open:hover {
  text-decoration: underline;
}

.remove {
  flex: none;
  padding: 4px 10px;
  border: 1px solid #fecaca;
  border-radius: 8px;
  background: #fff;
  color: #b91c1c;
  cursor: pointer;
  font-size: 13px;
}

.remove:hover {
  background: #fef2f2;
}

.empty {
  padding: 28px 0;
  text-align: center;
  color: #9ca3af;
  border: 1px dashed #e5e7eb;
  border-radius: 12px;
}

.hint {
  margin-top: 20px;
  font-size: 13px;
  color: #6b7280;
}

code {
  padding: 1px 5px;
  border-radius: 5px;
  background: #f3f4f6;
}
</style>

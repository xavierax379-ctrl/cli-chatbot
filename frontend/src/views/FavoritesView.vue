<script setup>
import { onMounted } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { useChatStore } from '@/stores/chat'

const chat = useChatStore()
const router = useRouter()

onMounted(() => {
  chat.loadFavorites()
})

function openFavorite(item) {
  router.push({
    name: 'chat',
    params: { sessionId: item.session_id },
    query: { message: String(item.message_id) },
  })
}

function removeFavorite(item) {
  chat.removeFavorite(item.message_id)
}

function formatTime(value) {
  if (!value) return ''
  // 数据库里是 SQLite 的 UTC 文本时间，展示时转成本地时间
  const date = new Date(`${value.replace(' ', 'T')}Z`)
  if (Number.isNaN(date.getTime())) return value
  const pad = (n) => String(n).padStart(2, '0')
  return `${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}
</script>

<template>
  <div class="favorites-view">
    <header class="head">
      <div class="head-text">
        <h1>我的收藏</h1>
        <p class="sub">
          收藏的助手回答会连同原会话一起保存在这里；点击「查看原会话」可以回到对话中的那条回答。
        </p>
      </div>
      <span v-if="chat.favorites.length" class="count">共 {{ chat.favorites.length }} 条</span>
    </header>

    <p v-if="chat.favoritesError" class="error">{{ chat.favoritesError }}</p>

    <p v-if="chat.favoritesLoading && !chat.favorites.length" class="loading">正在加载收藏…</p>

    <ul v-else-if="chat.favorites.length" class="list">
      <li v-for="item in chat.favorites" :key="item.message_id" class="card">
        <div class="meta">
          <span
            class="session"
            :title="
              item.session_title
                ? `会话：${item.session_title}（${item.session_id}）`
                : `会话：${item.session_id}`
            "
          >
            <span class="session-label">会话</span>
            <span class="session-name">{{ item.session_title || item.session_id }}</span>
            <span v-if="item.session_title" class="session-id">{{ item.session_id }}</span>
          </span>
          <span class="time">收藏于 {{ formatTime(item.created_at) }}</span>
        </div>

        <p v-if="item.question" class="question">
          <span class="label q" aria-hidden="true">问</span>
          <span>{{ item.question }}</span>
        </p>

        <p class="answer">
          <span class="label a" aria-hidden="true">答</span>
          <span class="answer-text">{{ item.answer }}</span>
        </p>

        <div class="actions">
          <button class="btn primary" type="button" @click="openFavorite(item)">查看原会话 →</button>
          <button class="btn ghost" type="button" @click="removeFavorite(item)">取消收藏</button>
        </div>
      </li>
    </ul>

    <div v-else-if="!chat.favoritesLoading" class="empty">
      <div class="empty-star" aria-hidden="true">☆</div>
      <h2>还没有收藏的回答</h2>
      <p>在聊天页里，点击助手回答下方的「☆ 收藏」，它就会出现在这里。</p>
      <RouterLink class="btn primary" :to="{ name: 'chat' }">去聊天</RouterLink>
    </div>
  </div>
</template>

<style scoped>
.favorites-view {
  max-width: 860px;
  margin: 0 auto;
  padding: 28px 20px 64px;
}

.head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 18px;
}

h1 {
  margin: 0;
  font-size: 22px;
}

.sub {
  margin: 6px 0 0;
  font-size: 13px;
  line-height: 1.6;
  color: #6b7280;
}

.count {
  flex: none;
  padding: 3px 11px;
  border-radius: 999px;
  background: #fef3c7;
  color: #b45309;
  font-size: 13px;
  font-weight: 600;
}

.error {
  margin: 0 0 12px;
  padding: 8px 12px;
  border-radius: 9px;
  background: #fef2f2;
  color: #b91c1c;
  font-size: 13px;
}

.loading {
  padding: 28px 0;
  text-align: center;
  color: #9ca3af;
  font-size: 14px;
}

.list {
  margin: 0;
  padding: 0;
  list-style: none;
  display: grid;
  gap: 12px;
}

.card {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 16px 18px;
  border: 1px solid #e5e7eb;
  border-radius: 14px;
  background: #ffffff;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
}

.card:hover {
  border-color: #fde68a;
}

.meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-size: 12px;
  color: #6b7280;
}

.session {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  color: #4b5563;
}

.session-label {
  flex: none;
}

.session-name {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: #374151;
}

.session-id {
  flex: none;
  max-width: 45%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 11px;
  color: #9ca3af;
}

.time {
  flex: none;
}

.question,
.answer {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  margin: 0;
  font-size: 14px;
  line-height: 1.7;
  word-break: break-word;
}

.question {
  padding: 8px 10px;
  border-radius: 10px;
  background: #f8fafc;
  color: #4b5563;
}

.answer {
  color: #111827;
}

.answer-text {
  white-space: pre-wrap;
}

.label {
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  margin-top: 1px;
  border-radius: 7px;
  font-size: 12px;
  font-weight: 700;
}

.label.q {
  background: #eff6ff;
  color: #2563eb;
}

.label.a {
  background: #fef3c7;
  color: #b45309;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 2px;
}

.btn {
  display: inline-flex;
  align-items: center;
  padding: 7px 13px;
  border-radius: 9px;
  border: 1px solid transparent;
  font-size: 13px;
  cursor: pointer;
  text-decoration: none;
}

.primary {
  background: #2563eb;
  color: #ffffff;
}

.primary:hover {
  opacity: 0.9;
}

.ghost {
  background: #ffffff;
  border-color: #e5e7eb;
  color: #4b5563;
}

.ghost:hover {
  background: #f9fafb;
}

.empty {
  padding: 36px 20px;
  text-align: center;
  border: 1px dashed #e5e7eb;
  border-radius: 14px;
  background: #ffffff;
}

.empty-star {
  color: #f59e0b;
  font-size: 40px;
  line-height: 1;
  margin-bottom: 10px;
}

.empty h2 {
  margin: 0 0 6px;
  font-size: 18px;
}

.empty p {
  margin: 0 0 18px;
  font-size: 13px;
  color: #6b7280;
}

@media (max-width: 600px) {
  .favorites-view {
    padding: 20px 14px 48px;
  }

  .head {
    flex-direction: column;
  }

  .meta {
    flex-wrap: wrap;
    gap: 4px 12px;
  }

  .card {
    padding: 14px;
  }
}
</style>

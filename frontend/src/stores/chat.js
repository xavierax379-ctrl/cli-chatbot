import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { api } from '@/api/client'
import { streamChat } from '@/api/stream'

/**
 * 聊天状态集中在这里：会话、当前会话、消息、加载/错误、Agent 步骤与来源。
 * 组件只读写 store，不互相传大对象。
 */
export const useChatStore = defineStore('chat', () => {
  const sessions = ref([])
  const activeId = ref('')
  const messages = ref([])
  const loading = ref(false)
  const error = ref('')
  const steps = ref([])
  const sources = ref([])

  let controller = null

  const activeSession = computed(
    () => sessions.value.find((item) => item.id === activeId.value) || null,
  )

  async function loadSessions() {
    try {
      const data = await api.listSessions()
      sessions.value = (data.sessions || []).map((id) => ({ id }))
    } catch (e) {
      error.value = e.message || '加载会话失败'
    }
  }

  async function loadMessages(id) {
    activeId.value = id
    loading.value = true
    error.value = ''
    steps.value = []
    sources.value = []
    try {
      const data = await api.listMessages(id)
      messages.value = data.messages || []
    } catch (e) {
      messages.value = []
      // 地址栏里是不存在的会话时后端返回 404，按空会话展示即可
      if (e.status !== 404) error.value = e.message || '加载消息失败'
    } finally {
      loading.value = false
    }
  }

  async function createSession() {
    error.value = ''
    try {
      // 先在后端落库，这样刷新页面或重启服务后新会话仍在
      const data = await api.createSession()
      const sessionId = data.session_id
      if (!sessionId) throw new Error('后端没有返回会话 ID')
      if (!sessions.value.some((item) => item.id === sessionId)) {
        sessions.value.unshift({ id: sessionId })
      }
      activeId.value = sessionId
      messages.value = []
      steps.value = []
      sources.value = []
      return sessionId
    } catch (e) {
      error.value = e.message || '新建会话失败'
      return ''
    }
  }

  async function removeSession(id) {
    error.value = ''
    try {
      await api.deleteSession(id)
    } catch (e) {
      if (e.status !== 404) {
        error.value = e.message || '删除会话失败'
        return false
      }
    }
    sessions.value = sessions.value.filter((item) => item.id !== id)
    if (activeId.value === id) {
      activeId.value = sessions.value[0]?.id || ''
      messages.value = []
    }
    return true
  }

  async function send(text, { useAgent = false, useStream = true } = {}) {
    let id = activeId.value
    if (!id) {
      // 空库时直接输入并发送：先创建一个持久化会话，再发给后端
      id = await createSession()
      if (!id) return
    }
    activeId.value = id
    error.value = ''
    steps.value = []
    sources.value = []

    messages.value.push({ role: 'user', content: text })
    messages.value.push({ role: 'assistant', content: '' })
    const index = messages.value.length - 1

    loading.value = true
    controller = new AbortController()

    try {
      if (useAgent) {
        const data = await api.agent(id, text)
        messages.value[index].content = data.reply
        steps.value = data.steps || []
        sources.value = data.sources || []
      } else if (useStream) {
        await streamChat({
          sessionId: id,
          message: text,
          signal: controller.signal,
          onDelta: (delta) => {
            messages.value[index].content += delta
          },
        })
      } else {
        const data = await api.chat(id, text)
        messages.value[index].content = data.reply
      }

      if (!messages.value[index].content) {
        messages.value[index].content = '（模型没有返回内容）'
      }
    } catch (e) {
      if (e.name === 'AbortError') {
        error.value = '已停止生成'
      } else {
        // 请求失败时后端没有写入历史，界面也把这条提问一起撤掉，保持一致
        messages.value.splice(index - 1, 2)
        error.value = e.message || '请求失败'
      }
    } finally {
      loading.value = false
      controller = null
      loadSessions()
    }
  }

  function stop() {
    if (controller) {
      controller.abort()
      controller = null
    }
    loading.value = false
  }

  return {
    sessions,
    activeId,
    messages,
    loading,
    error,
    steps,
    sources,
    activeSession,
    loadSessions,
    loadMessages,
    createSession,
    removeSession,
    send,
    stop,
  }
})

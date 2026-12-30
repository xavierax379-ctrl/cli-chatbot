import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { api } from '@/api/client'
import { streamChat } from '@/api/stream'

/**
 * 聊天状态集中在这里：会话（含手动名称）、当前会话、消息、收藏、加载/错误、Agent 步骤与来源。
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
  const favorites = ref([])
  const favoritesLoading = ref(false)
  const favoritesError = ref('')

  let controller = null

  const activeSession = computed(
    () => sessions.value.find((item) => item.id === activeId.value) || null,
  )

  async function loadSessions() {
    try {
      const data = await api.listSessions()
      const titles = data.titles || {}
      sessions.value = (data.sessions || []).map((id) => ({ id, title: titles[id] || '' }))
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
        sessions.value.unshift({ id: sessionId, title: '' })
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

  /** 手动命名会话；失败时返回 false 并保留编辑状态，由调用方决定是否关闭输入框。 */
  async function renameSession(id, title) {
    if (!id) return false
    error.value = ''
    try {
      const data = await api.renameSession(id, title)
      const session = sessions.value.find((item) => item.id === id)
      if (session) session.title = data.title || ''
      favorites.value.forEach((item) => {
        if (item.session_id === id) item.session_title = data.title || ''
      })
      return true
    } catch (e) {
      error.value = e.message || '重命名失败'
      return false
    }
  }

  /**
   * 收藏状态只在后端落库；发送成功后重新取一次历史，
   * 给刚保存的 user / assistant 消息补上 id（收藏按钮需要），同时保留 Agent 的 steps / sources。
   */
  async function syncMessages(id) {
    try {
      const data = await api.listMessages(id)
      if (activeId.value === id) {
        messages.value = data.messages || []
      }
    } catch {
      // 拉取失败时保留本地消息；刷新页面后会重新带上 id 和收藏状态
    }
  }

  async function loadFavorites() {
    favoritesLoading.value = true
    favoritesError.value = ''
    try {
      const data = await api.listFavorites()
      favorites.value = data.favorites || []
    } catch (e) {
      favoritesError.value = e.message || '加载收藏失败'
    } finally {
      favoritesLoading.value = false
    }
  }

  async function addFavorite(message) {
    if (!message || !message.id) return false
    error.value = ''
    favoritesError.value = ''
    try {
      await api.addFavorite(message.id)
      message.favorite = true
      await loadFavorites()
      return true
    } catch (e) {
      error.value = e.message || '收藏失败'
      return false
    }
  }

  async function removeFavorite(messageId) {
    error.value = ''
    favoritesError.value = ''
    try {
      await api.removeFavorite(messageId)
      messages.value.forEach((message) => {
        if (message.id === messageId) message.favorite = false
      })
      favorites.value = favorites.value.filter((item) => item.message_id !== messageId)
      return true
    } catch (e) {
      const reason = e.message || '取消收藏失败'
      error.value = reason
      favoritesError.value = reason
      return false
    }
  }

  async function toggleFavorite(message) {
    if (!message || !message.id) return
    if (message.favorite) await removeFavorite(message.id)
    else await addFavorite(message)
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
    // 收藏跟随会话级联删除，重新拉取以更新左下角数量与收藏页
    favorites.value = favorites.value.filter((item) => item.session_id !== id)
    await loadFavorites()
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
    let completed = false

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
      completed = true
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
      if (completed) await syncMessages(id)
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
    favorites,
    favoritesLoading,
    favoritesError,
    activeSession,
    loadSessions,
    loadMessages,
    createSession,
    renameSession,
    removeSession,
    loadFavorites,
    addFavorite,
    removeFavorite,
    toggleFavorite,
    send,
    stop,
  }
})

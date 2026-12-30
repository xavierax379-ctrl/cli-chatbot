// 统一封装请求：拼 BASE、解析错误、把 HTTP 状态码挂在 error 上，页面好区分 404/502
import { API_BASE as BASE } from './base'

async function request(path, options = {}) {
  let response
  try {
    response = await fetch(`${BASE}${path}`, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    })
  } catch {
    const error = new Error('网络连接失败，请确认后端已在 8000 端口启动')
    error.status = 0
    throw error
  }

  if (!response.ok) {
    let detail = ''
    try {
      const data = await response.json()
      detail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)
    } catch {
      detail = await response.text().catch(() => '')
    }
    const error = new Error(detail || `请求失败（HTTP ${response.status}）`)
    error.status = response.status
    throw error
  }

  return response.status === 204 ? null : response.json()
}

export const api = {
  listSessions: () => request('/sessions?with_titles=1'),
  createSession: () => request('/sessions', { method: 'POST' }),
  renameSession: (sessionId, title) =>
    request(`/sessions/${encodeURIComponent(sessionId)}`, {
      method: 'PATCH',
      body: JSON.stringify({ title }),
    }),
  listMessages: (sessionId) => request(`/sessions/${encodeURIComponent(sessionId)}/messages`),
  deleteSession: (sessionId) =>
    request(`/sessions/${encodeURIComponent(sessionId)}`, { method: 'DELETE' }),
  chat: (sessionId, message) =>
    request('/chat', {
      method: 'POST',
      body: JSON.stringify({ session_id: sessionId, message }),
    }),
  agent: (sessionId, message) =>
    request('/agent', {
      method: 'POST',
      body: JSON.stringify({ session_id: sessionId, message }),
    }),
  listFavorites: () => request('/favorites'),
  addFavorite: (messageId) =>
    request('/favorites', {
      method: 'POST',
      body: JSON.stringify({ message_id: messageId }),
    }),
  removeFavorite: (messageId) =>
    request(`/favorites/${encodeURIComponent(messageId)}`, { method: 'DELETE' }),
}

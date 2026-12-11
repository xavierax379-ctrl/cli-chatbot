const BASE = import.meta.env.VITE_API_BASE || '/api'

/**
 * 普通聊天的流式读取：后端返回 text/plain，每收到一段就交给 onDelta。
 * Agent 模式走 /agent 一次性返回，不需要这个函数。
 */
export async function streamChat({ sessionId, message, signal, onDelta }) {
  const response = await fetch(`${BASE}/chat/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, message }),
    signal,
  })

  if (!response.ok) {
    const error = new Error(`请求失败（HTTP ${response.status}）`)
    error.status = response.status
    throw error
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()

  for (;;) {
    const { value, done } = await reader.read()
    if (done) break
    onDelta(decoder.decode(value, { stream: true }))
  }
}

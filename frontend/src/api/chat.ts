const API_BASE = '/api'

export interface ChatMessage {
  role: string
  content: string
}

export interface ChatResponse {
  session_id: string
  message: ChatMessage
  done: boolean
}

/** 会话列表项（后端返回，无 messages） */
export interface SessionListItem {
  session_id: string
  user_id: string
  merchant_id: number | null
  merchant_name: string | null
  title: string | null
  status: number
  message_count: number
  created_at: string
  updated_at: string
}

/** 会话详情（含 messages，后端为准） */
export interface SessionDetail extends SessionListItem {
  messages: { id?: number; session_id?: string; role: string; content: string; meta?: unknown; created_at?: string }[]
}

export async function chatApi(
  sessionId: string | undefined,
  messages: ChatMessage[],
  options?: { userId?: number; merchantId?: number }
): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE}/chat/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId ?? null,
      messages,
      user_id: options?.userId ?? null,
      merchant_id: options?.merchantId ?? null,
    }),
  })
  if (!res.ok) throw new Error(res.statusText)
  return res.json()
}

export async function listSessionsApi(userId: number): Promise<SessionListItem[]> {
  const res = await fetch(`${API_BASE}/chat/sessions?user_id=${encodeURIComponent(userId)}`)
  if (!res.ok) throw new Error(res.statusText)
  const json = await res.json()
  return json.data ?? []
}

export async function getSessionApi(sessionId: string, userId: number): Promise<SessionDetail> {
  const res = await fetch(
    `${API_BASE}/chat/sessions/${encodeURIComponent(sessionId)}?user_id=${encodeURIComponent(userId)}`
  )
  if (!res.ok) throw new Error(res.statusText)
  const json = await res.json()
  return json.data
}

export async function createSessionApi(
  userId: number,
  opts?: { merchantId?: number; title?: string }
): Promise<{ session_id: string }> {
  const res = await fetch(`${API_BASE}/chat/sessions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ user_id: userId, merchant_id: opts?.merchantId ?? null, title: opts?.title ?? null }),
  })
  if (!res.ok) throw new Error(res.statusText)
  const json = await res.json()
  return json.data
}

/** 清除当前会话的历史上下文（删除该会话下全部消息），下次对话将不带历史。 */
export async function clearSessionContextApi(sessionId: string, userId: number): Promise<{ ok: boolean }> {
  const res = await fetch(
    `${API_BASE}/chat/sessions/${encodeURIComponent(sessionId)}/clear-context?user_id=${encodeURIComponent(userId)}`,
    { method: 'POST' }
  )
  if (!res.ok) throw new Error(res.statusText)
  const json = await res.json()
  return json.data
}

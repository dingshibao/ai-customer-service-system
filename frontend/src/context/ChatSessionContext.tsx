import { createContext, useContext, useCallback, useState, useEffect, type ReactNode } from 'react'
import {
  listSessionsApi,
  getSessionApi,
  createSessionApi,
  type SessionListItem,
  type SessionDetail,
} from '../api/chat'

export interface StoredMessage {
  role: 'user' | 'assistant'
  content: string
}

export interface StoredSession {
  sessionId: string
  merchantId?: number
  merchantName?: string
  messages: StoredMessage[]
  updatedAt: number
}

const STORAGE_PREFIX = 'ai-cs-chat-'

function storageKey(userId: number) {
  return `${STORAGE_PREFIX}${userId}`
}

function loadSessionsFromCache(userId: number): StoredSession[] {
  try {
    const raw = localStorage.getItem(storageKey(userId))
    if (!raw) return []
    const parsed = JSON.parse(raw) as Record<string, Omit<StoredSession, 'sessionId'> & { sessionId?: string }>
    return Object.entries(parsed).map(([sid, s]) => ({
      ...s,
      sessionId: s.sessionId ?? sid,
    }))
  } catch {
    return []
  }
}

function saveSessionsToCache(userId: number, sessions: StoredSession[]) {
  const obj: Record<string, StoredSession> = {}
  sessions.forEach((s) => {
    obj[s.sessionId] = s
  })
  localStorage.setItem(storageKey(userId), JSON.stringify(obj))
}

function listItemToStoredSession(row: SessionListItem): StoredSession {
  const updatedAt = row.updated_at ? new Date(row.updated_at).getTime() : Date.now()
  return {
    sessionId: row.session_id,
    merchantId: row.merchant_id,
    merchantName: row.title ?? undefined,
    messages: [],
    updatedAt,
  }
}

function detailToStoredSession(d: SessionDetail): StoredSession {
  const updatedAt = d.updated_at ? new Date(d.updated_at).getTime() : Date.now()
  return {
    sessionId: d.session_id,
    merchantId: d.merchant_id,
    merchantName: d.title ?? undefined,
    messages: (d.messages ?? []).map((m) => ({ role: m.role as 'user' | 'assistant', content: m.content })),
    updatedAt,
  }
}

type ChatSessionContextValue = {
  sessions: StoredSession[]
  getSession: (sessionId: string) => StoredSession | undefined
  /** 从后端拉取会话详情（含消息），并写入缓存 */
  loadSession: (sessionId: string) => Promise<StoredSession | undefined>
  /** 按商家 ID 查找已有会话（从当前缓存读，需先 refreshSessions） */
  findSessionByMerchantId: (merchantId: number) => StoredSession | undefined
  saveSession: (session: StoredSession) => void
  createSession: (opts?: { merchantId?: number; merchantName?: string }) => Promise<StoredSession>
  removeSession: (sessionId: string) => void
  refreshSessions: () => Promise<void>
}

const ChatSessionContext = createContext<ChatSessionContextValue | null>(null)

export function ChatSessionProvider({
  children,
  userId,
}: {
  children: ReactNode
  userId: number | null
}) {
  const [sessions, setSessions] = useState<StoredSession[]>([])

  const refreshSessions = useCallback(async () => {
    if (userId == null) {
      setSessions([])
      return
    }
    try {
      const rows = await listSessionsApi(userId)
      const list = rows.map(listItemToStoredSession)
      list.sort((a, b) => b.updatedAt - a.updatedAt)
      saveSessionsToCache(userId, list)
      setSessions(list)
    } catch {
      setSessions(loadSessionsFromCache(userId))
    }
  }, [userId])

  useEffect(() => {
    refreshSessions()
  }, [refreshSessions])

  const saveSession = useCallback(
    (session: StoredSession) => {
      if (userId == null) return
      const list = loadSessionsFromCache(userId)
      const idx = list.findIndex((s) => s.sessionId === session.sessionId)
      const next = { ...session, updatedAt: session.updatedAt || Date.now() }
      const newList = idx >= 0 ? [...list.slice(0, idx), next, ...list.slice(idx + 1)] : [next, ...list]
      newList.sort((a, b) => b.updatedAt - a.updatedAt)
      saveSessionsToCache(userId, newList)
      setSessions(newList)
    },
    [userId]
  )

  const loadSession = useCallback(
    async (sessionId: string): Promise<StoredSession | undefined> => {
      if (userId == null) return undefined
      try {
        const data = await getSessionApi(sessionId, userId)
        if (!data) return undefined
        const session = detailToStoredSession(data)
        saveSession(session)
        return session
      } catch {
        return loadSessionsFromCache(userId).find((s) => s.sessionId === sessionId)
      }
    },
    [userId, saveSession]
  )

  const createSession = useCallback(
    async (opts?: { merchantId?: number; merchantName?: string }): Promise<StoredSession> => {
      if (userId == null) throw new Error('未登录')
      const { session_id } = await createSessionApi(userId, opts)
      const session: StoredSession = {
        sessionId: session_id,
        merchantId: opts?.merchantId,
        merchantName: opts?.merchantName,
        messages: [],
        updatedAt: Date.now(),
      }
      saveSession(session)
      return session
    },
    [userId, saveSession]
  )

  const getSession = useCallback(
    (sessionId: string): StoredSession | undefined => {
      if (userId == null) return undefined
      return loadSessionsFromCache(userId).find((s) => s.sessionId === sessionId)
    },
    [userId]
  )

  const findSessionByMerchantId = useCallback(
    (merchantId: number): StoredSession | undefined => {
      if (userId == null) return undefined
      return loadSessionsFromCache(userId).find((s) => s.merchantId === merchantId)
    },
    [userId]
  )

  const removeSession = useCallback(
    (sessionId: string) => {
      if (userId == null) return
      const list = loadSessionsFromCache(userId).filter((s) => s.sessionId !== sessionId)
      saveSessionsToCache(userId, list)
      setSessions(list)
    },
    [userId]
  )

  const value: ChatSessionContextValue = {
    sessions,
    getSession,
    findSessionByMerchantId,
    saveSession,
    createSession,
    removeSession,
    refreshSessions,
  }

  return <ChatSessionContext.Provider value={value}>{children}</ChatSessionContext.Provider>
}

export function useChatSessions() {
  const ctx = useContext(ChatSessionContext)
  if (!ctx) throw new Error('useChatSessions must be used within ChatSessionProvider')
  return ctx
}

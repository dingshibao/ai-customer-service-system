import { useState, useRef, useEffect, type ChangeEvent, type KeyboardEvent } from 'react'
import { useParams } from 'react-router-dom'
import { chatApi, clearSessionContextApi } from '../api/chat'
import type { StoredSession, StoredMessage } from '../context/ChatSessionContext'
import './Chat.css'

const QUICK_SUGGESTIONS = [
  '这款产品价格多少？',
  '我想退货怎么操作？',
  '我的快递到哪了？',
  '有其他问题想咨询',
]

interface ChatBoxProps {
  userId: number
  getSession: (sessionId: string) => StoredSession | undefined
  saveSession: (session: StoredSession) => void
  loadSession: (sessionId: string) => Promise<StoredSession | undefined>
}

export function ChatBox({ userId, getSession, saveSession, loadSession }: ChatBoxProps) {
  const { sessionId: routeSessionId } = useParams<{ sessionId: string }>()
  const [messages, setMessages] = useState<StoredMessage[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [clearing, setClearing] = useState(false)
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(routeSessionId ?? null)
  const listRef = useRef<HTMLDivElement>(null)

  // 会话详情以后端为准：先拉取再展示，并写入 localStorage 缓存
  useEffect(() => {
    const sid = routeSessionId ?? null
    setCurrentSessionId(sid)
    if (sid) {
      loadSession(sid).then((session) => {
        setMessages(session?.messages ?? [])
      })
    } else {
      setMessages([])
    }
  }, [routeSessionId, loadSession])

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages])

  const persistSession = (newMessages: StoredMessage[], sid: string) => {
    const existing = getSession(sid)
    saveSession({
      sessionId: sid,
      merchantId: existing?.merchantId,
      merchantName: existing?.merchantName,
      messages: newMessages,
      updatedAt: Date.now(),
    })
  }

  const sendMessage = async (text: string) => {
    const trimmed = text.trim()
    if (!trimmed || loading) return

    setInput('')
    const userMsg: StoredMessage = { role: 'user', content: trimmed }
    const nextMessages = [...messages, userMsg]
    setMessages(nextMessages)
    setLoading(true)

    try {
      const history = nextMessages.map((m) => ({ role: m.role, content: m.content }))
      const existing = currentSessionId ? getSession(currentSessionId) : undefined
      const res = await chatApi(currentSessionId ?? undefined, history, {
        userId,
        merchantId: existing?.merchantId,
      })
      const sid = res.session_id
      if (!currentSessionId) setCurrentSessionId(sid)

      const assistantMsg: StoredMessage = { role: 'assistant', content: res.message.content }
      const full = [...nextMessages, assistantMsg]
      setMessages(full)
      persistSession(full, sid)
    } catch {
      const errMsg: StoredMessage = { role: 'assistant', content: '网络或服务异常，请稍后重试。' }
      const full = [...nextMessages, errMsg]
      setMessages(full)
      if (currentSessionId) persistSession(full, currentSessionId)
    } finally {
      setLoading(false)
    }
  }

  const send = () => sendMessage(input)
  const onSuggestionClick = (s: string) => sendMessage(s)

  const clearContext = async () => {
    if (!currentSessionId || clearing || loading) return
    if (messages.length === 0) return
    if (!window.confirm('确定要清除本会话的历史上下文吗？之后将重新开始对话，不再携带之前的聊天记录。')) return
    setClearing(true)
    try {
      await clearSessionContextApi(currentSessionId, userId)
      setMessages([])
      persistSession([], currentSessionId)
    } catch {
      window.alert('清除失败，请稍后重试。')
    } finally {
      setClearing(false)
    }
  }

  const currentSession = currentSessionId ? getSession(currentSessionId) : undefined
  const merchantLabel = currentSession?.merchantName ?? null

  return (
    <div className="chatbot chatbox-embed">
      <div className="chatbot-header">
        <div className="chatbot-avatar" aria-hidden />
        <div className="chatbot-title-wrap">
          <h2 className="chatbot-title">{merchantLabel ? `${merchantLabel} 智能客服` : '智能客服'}</h2>
          <p className="chatbot-subtitle">
            {merchantLabel ? `正在与 ${merchantLabel} 客服对话` : '售前 · 售后 · 物流 · 综合咨询'}
          </p>
        </div>
        {currentSessionId && messages.length > 0 && (
          <button
            type="button"
            className="chatbot-header-clear"
            onClick={clearContext}
            disabled={clearing || loading}
            title="清除历史上下文，重新开始对话"
            aria-label="清除历史上下文"
          >
            {clearing ? '清除中…' : '清除上下文'}
          </button>
        )}
      </div>

      <div className="chatbot-messages" ref={listRef}>
        {messages.length === 0 && (
          <div className="chatbot-welcome">
            <p className="chatbot-welcome-text">你好，我是智能客服，有什么可以帮您？</p>
            <p className="chatbot-welcome-hint">您可以直接输入问题，或点击下方试试：</p>
            <div className="chatbot-suggestions">
              {QUICK_SUGGESTIONS.map((s, i) => (
                <button
                  key={i}
                  type="button"
                  className="chatbot-suggestion"
                  onClick={() => onSuggestionClick(s)}
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`chatbot-bubble chatbot-bubble--${m.role}`}>
            {m.role === 'assistant' && <span className="chatbot-bubble-avatar" aria-hidden />}
            <div className="chatbot-bubble-inner">
              <div className="chatbot-bubble-content">{m.content}</div>
            </div>
          </div>
        ))}
        {loading && (
          <div className="chatbot-bubble chatbot-bubble--assistant">
            <span className="chatbot-bubble-avatar" aria-hidden />
            <div className="chatbot-bubble-inner">
              <div className="chatbot-bubble-content chatbot-typing">
                <span /><span /><span />
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="chatbot-input-wrap">
        <input
          className="chatbot-input"
          value={input}
          onChange={(e: ChangeEvent<HTMLInputElement>) => setInput(e.target.value)}
          onKeyDown={(e: KeyboardEvent<HTMLInputElement>) => e.key === 'Enter' && !e.shiftKey && send()}
          placeholder="输入您的问题…"
          disabled={loading}
          aria-label="输入消息"
        />
        <button
          type="button"
          className="chatbot-send"
          onClick={send}
          disabled={loading || !input.trim()}
          aria-label="发送"
        >
          发送
        </button>
      </div>
    </div>
  )
}

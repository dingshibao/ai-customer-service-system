import React, { useState, useRef, useEffect } from 'react'
import { chatApi } from '../api/chat'
import './Chat.css'

export interface Message {
  role: 'user' | 'assistant'
  content: string
}

interface ChatProps {
  sessionId: string | null
  onSessionReady: (id: string) => void
}

const QUICK_SUGGESTIONS = [
  '这款手机价格多少？',
  '我想退货怎么操作？',
  '我的快递到哪了？',
  '有其他问题想咨询',
]

export function Chat({ sessionId, onSessionReady }: ChatProps) {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [currentSessionId, setCurrentSessionId] = useState(sessionId)
  const listRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (sessionId) setCurrentSessionId(sessionId)
  }, [sessionId])

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages])

  const sendMessage = async (text: string) => {
    const trimmed = text.trim()
    if (!trimmed || loading) return

    setInput('')
    const userMsg: Message = { role: 'user', content: trimmed }
    setMessages((prev: Message[]) => [...prev, userMsg])
    setLoading(true)

    try {
      const history = [...messages, userMsg].map((m) => ({
        role: m.role,
        content: m.content,
      }))
      const res = await chatApi(currentSessionId ?? undefined, history)
      if (res.session_id && !currentSessionId) {
        setCurrentSessionId(res.session_id)
        onSessionReady(res.session_id)
      }
      setMessages((prev: Message[]) => [
        ...prev,
        { role: 'assistant', content: res.message.content },
      ])
    } catch {
      setMessages((prev: Message[]) => [
        ...prev,
        { role: 'assistant', content: '网络或服务异常，请稍后重试。' },
      ])
    } finally {
      setLoading(false)
    }
  }

  const send = () => sendMessage(input)
  const onSuggestionClick = (s: string) => sendMessage(s)

  return (
    <div className="chatbot">
      <div className="chatbot-header">
        <div className="chatbot-avatar" aria-hidden />
        <div className="chatbot-title-wrap">
          <h2 className="chatbot-title">智能客服</h2>
          <p className="chatbot-subtitle">售前 · 售后 · 物流 · 综合咨询</p>
        </div>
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
        {messages.map((m: Message, i: number) => (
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
          onChange={(e: React.ChangeEvent<HTMLInputElement>) => setInput(e.target.value)}
          onKeyDown={(e: React.KeyboardEvent<HTMLInputElement>) => e.key === 'Enter' && !e.shiftKey && send()}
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

import { useEffect, useRef } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useUser } from '../context/UserContext'
import { useChatSessions } from '../context/ChatSessionContext'
import { ChatBox } from '../components/ChatBox'
import './ChatPages.css'

export function ChatSessionList() {
  const navigate = useNavigate()
  const { currentUser } = useUser()
  const { sessions, createSession, refreshSessions, findSessionByMerchantId } = useChatSessions()
  const [searchParams] = useSearchParams()
  const merchantId = searchParams.get('merchantId')
  const merchantName = searchParams.get('merchantName')

  useEffect(() => {
    refreshSessions()
  }, [refreshSessions])

  const didRedirect = useRef(false)
  useEffect(() => {
    if (!merchantId || !merchantName || !currentUser || didRedirect.current) return
    didRedirect.current = true
    const mid = parseInt(merchantId, 10)
    if (Number.isNaN(mid)) return
    ;(async () => {
      await refreshSessions()
      const existing = findSessionByMerchantId(mid)
      if (existing) {
        navigate(`/chat/${existing.sessionId}`, { replace: true })
      } else {
        const session = await createSession({
          merchantId: mid,
          merchantName: decodeURIComponent(merchantName),
        })
        navigate(`/chat/${session.sessionId}`, { replace: true })
      }
    })()
  }, [merchantId, merchantName, currentUser, findSessionByMerchantId, createSession, navigate, refreshSessions])

  if (!currentUser) {
    return (
      <div className="chat-pages">
        <div className="page-empty">请先在右上角选择用户</div>
      </div>
    )
  }

  return (
    <div className="chat-pages">
      <div className="chat-list-header">
        <h1 className="page-title">聊天消息</h1>
        <p className="page-desc">当前用户：{currentUser.nickname || `用户 ${currentUser.id}`}</p>
      </div>
      <div className="chat-session-list">
        {sessions.length === 0 && (
          <div className="chat-session-empty">
            <p>暂无会话，可从商家详情页「联系智能客服」开始对话</p>
          </div>
        )}
        {sessions.map((s) => (
          <button
            key={s.sessionId}
            type="button"
            className="chat-session-item"
            onClick={() => navigate(`/chat/${s.sessionId}`)}
          >
            <div className="chat-session-preview">
              {s.merchantName ? `与 ${s.merchantName} 的对话` : s.title || '智能客服对话'}
            </div>
            <div className="chat-session-meta">
              {s.messages.length > 0
                ? s.messages[s.messages.length - 1].content.slice(0, 40) + (s.messages[s.messages.length - 1].content.length > 40 ? '…' : '')
                : s.title || '暂无消息'}
            </div>
            <div className="chat-session-time">
              {new Date(s.updatedAt).toLocaleString('zh-CN')}
            </div>
          </button>
        ))}
      </div>
    </div>
  )
}

export function ChatRoom() {
  const { currentUser } = useUser()
  const { getSession, saveSession, loadSession } = useChatSessions()
  const navigate = useNavigate()

  if (!currentUser) {
    return (
      <div className="chat-pages">
        <div className="page-empty">请先在右上角选择用户</div>
      </div>
    )
  }

  return (
    <div className="chat-pages chat-room-wrap">
      <div className="chat-room-header">
        <button type="button" className="page-back-btn" onClick={() => navigate('/chat')}>
          ← 返回会话列表
        </button>
      </div>
      <div className="chat-room-main">
        <ChatBox
          userId={currentUser.id}
          getSession={getSession}
          saveSession={saveSession}
          loadSession={loadSession}
        />
      </div>
    </div>
  )
}

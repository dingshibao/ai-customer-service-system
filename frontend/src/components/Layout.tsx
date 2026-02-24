import { useState } from 'react'
import { Link, Outlet, useLocation } from 'react-router-dom'
import { useUser } from '../context/UserContext'
import './Layout.css'

const NAV = [
  { path: '/products', label: '商品', icon: '🛒' },
  { path: '/orders', label: '订单', icon: '📋' },
  { path: '/chat', label: '聊天消息', icon: '💬' },
]

export function Layout() {
  const { currentUser, users, setCurrentUserById } = useUser()
  const location = useLocation()
  const [userDropdownOpen, setUserDropdownOpen] = useState(false)

  return (
    <div className="layout">
      <aside className="layout-sidebar">
        <div className="layout-sidebar-brand">AI 客服</div>
        <nav className="layout-nav">
          {NAV.map(({ path, label, icon }) => (
            <Link
              key={path}
              to={path}
              className={`layout-nav-item ${location.pathname.startsWith(path) ? 'layout-nav-item--active' : ''}`}
            >
              <span className="layout-nav-icon">{icon}</span>
              <span>{label}</span>
            </Link>
          ))}
        </nav>
      </aside>
      <div className="layout-main">
        <header className="layout-header">
          <div className="layout-header-spacer" />
          <div className="layout-header-user">
            <button
              type="button"
              className="layout-user-trigger"
              onClick={() => setUserDropdownOpen((o) => !o)}
              aria-expanded={userDropdownOpen}
              aria-haspopup="true"
            >
              <span className="layout-user-avatar">👤</span>
              <span className="layout-user-name">
                {currentUser ? currentUser.nickname || `用户 ${currentUser.id}` : '未选择用户'}
              </span>
              <span className="layout-user-chevron">▼</span>
            </button>
            {userDropdownOpen && (
              <>
                <div
                  className="layout-user-backdrop"
                  aria-hidden
                  onClick={() => setUserDropdownOpen(false)}
                />
                <div className="layout-user-dropdown">
                  {users.map((u) => (
                    <button
                      key={u.id}
                      type="button"
                      className={`layout-user-option ${currentUser?.id === u.id ? 'layout-user-option--active' : ''}`}
                      onClick={() => {
                        setCurrentUserById(u.id)
                        setUserDropdownOpen(false)
                      }}
                    >
                      {u.nickname || `用户 ${u.id}`}
                      {u.phone ? ` (${u.phone})` : ''}
                    </button>
                  ))}
                  {users.length === 0 && (
                    <div className="layout-user-empty">暂无用户数据</div>
                  )}
                </div>
              </>
            )}
          </div>
        </header>
        <main className="layout-content">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

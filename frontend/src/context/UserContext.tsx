import { createContext, useContext, useState, useCallback, useEffect, type ReactNode } from 'react'
import { businessApi, User } from '../api/business'

type UserContextValue = {
  currentUser: User | null
  users: User[]
  setCurrentUserById: (id: number) => void
  refreshUsers: () => Promise<void>
}

const UserContext = createContext<UserContextValue | null>(null)

const STORAGE_KEY = 'ai-cs-current-user-id'

export function UserProvider({ children }: { children: ReactNode }) {
  const [users, setUsers] = useState<User[]>([])
  const [currentUser, setCurrentUser] = useState<User | null>(null)

  const refreshUsers = useCallback(async () => {
    try {
      const list = await businessApi.listUsers(500)
      setUsers(list)
      const savedId = localStorage.getItem(STORAGE_KEY)
      const id = savedId ? parseInt(savedId, 10) : list[0]?.id
      const user = list.find((u) => u.id === id) ?? list[0] ?? null
      setCurrentUser(user)
    } catch {
      setUsers([])
      setCurrentUser(null)
    }
  }, [])

  useEffect(() => {
    refreshUsers()
  }, [refreshUsers])

  const setCurrentUserById = useCallback((id: number) => {
    const user = users.find((u) => u.id === id) ?? null
    setCurrentUser(user)
    if (user) localStorage.setItem(STORAGE_KEY, String(user.id))
  }, [users])

  useEffect(() => {
    if (users.length && !currentUser) {
      const savedId = localStorage.getItem(STORAGE_KEY)
      const id = savedId ? parseInt(savedId, 10) : users[0].id
      const user = users.find((u) => u.id === id) ?? users[0]
      setCurrentUser(user)
    }
  }, [users, currentUser])

  const value: UserContextValue = {
    currentUser,
    users,
    setCurrentUserById,
    refreshUsers,
  }

  return <UserContext.Provider value={value}>{children}</UserContext.Provider>
}

export function useUser() {
  const ctx = useContext(UserContext)
  if (!ctx) throw new Error('useUser must be used within UserProvider')
  return ctx
}

import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api, setUnauthorizedHandler, tokenStore } from '../services/api'
import type { TokenResponse, User } from '../types'

interface AuthContextValue {
  user: User | null
  /** True while the stored token is being checked on first load. */
  initializing: boolean
  login: (email: string, password: string) => Promise<User>
  register: (data: Parameters<typeof api.register>[0]) => Promise<User>
  /** Stores the session returned by a successful invitation acceptance. */
  startSession: (result: TokenResponse) => User
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [initializing, setInitializing] = useState<boolean>(() => tokenStore.get() !== null)

  const logout = useCallback(() => {
    tokenStore.clear()
    setUser(null)
  }, [])

  // Restore the session if a token is stored.
  useEffect(() => {
    if (!tokenStore.get()) return
    let cancelled = false
    api
      .me()
      .then((me) => {
        if (!cancelled) setUser(me)
      })
      .catch(() => {
        tokenStore.clear()
      })
      .finally(() => {
        if (!cancelled) setInitializing(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  // Any 401 from the API (expired token) signs the user out.
  useEffect(() => {
    setUnauthorizedHandler(logout)
    return () => setUnauthorizedHandler(null)
  }, [logout])

  const login = useCallback(async (email: string, password: string) => {
    const result = await api.login({ email, password })
    tokenStore.set(result.access_token)
    setUser(result.user)
    return result.user
  }, [])

  const register = useCallback(async (data: Parameters<typeof api.register>[0]) => {
    const result = await api.register(data)
    tokenStore.set(result.access_token)
    setUser(result.user)
    return result.user
  }, [])

  const startSession = useCallback((result: TokenResponse) => {
    tokenStore.set(result.access_token)
    setUser(result.user)
    return result.user
  }, [])

  const value = useMemo(
    () => ({ user, initializing, login, register, startSession, logout }),
    [user, initializing, login, register, startSession, logout],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside <AuthProvider>')
  return context
}

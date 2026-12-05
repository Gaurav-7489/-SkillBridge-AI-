import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import api, { tokenStore } from '../services/api'

const AuthCtx = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(!!tokenStore.get())

  const loadMe = useCallback(async () => {
    try {
      const { data } = await api.get('/auth/me')
      setUser(data)
    } catch {
      tokenStore.clear()
      setUser(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (tokenStore.get()) loadMe()
    const onLogout = () => setUser(null)
    window.addEventListener('sb:logout', onLogout)
    return () => window.removeEventListener('sb:logout', onLogout)
  }, [loadMe])

  const establish = (data) => {
    tokenStore.set({ access_token: data.access_token, refresh_token: data.refresh_token })
    setUser(data.user)
    return data.user
  }
  const login = async (email, password) => establish((await api.post('/auth/login', { email, password })).data)
  const register = async (full_name, email, password) => establish((await api.post('/auth/register', { full_name, email, password })).data)
  const logout = async () => {
    const t = tokenStore.get()
    try { if (t?.refresh_token) await api.post('/auth/logout', { refresh_token: t.refresh_token }) } catch { /* ignore */ }
    tokenStore.clear()
    setUser(null)
  }
  const value = useMemo(() => ({ user, loading, login, register, logout, setUser }), [user, loading]) // eslint-disable-line
  return <AuthCtx.Provider value={value}>{children}</AuthCtx.Provider>
}
export const useAuth = () => useContext(AuthCtx)

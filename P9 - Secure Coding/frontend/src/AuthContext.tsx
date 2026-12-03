import { createContext, ReactNode, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { fetchProfile, loginRequest, setAccessToken, setUnauthorizedHandler, UserProfile } from './api'

type AuthContextValue = {
  profile: UserProfile | null
  ready: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [profile, setProfile] = useState<UserProfile | null>(null)
  const [ready, setReady] = useState(false)
  const logout = useCallback(() => { setAccessToken(null); setProfile(null); setReady(true) }, [])

  useEffect(() => {
    setUnauthorizedHandler(logout)
    setReady(true)
    return () => setUnauthorizedHandler(null)
  }, [logout])

  const login = useCallback(async (username: string, password: string) => {
    const token = await loginRequest(username, password)
    setAccessToken(token.access_token)
    try { setProfile(await fetchProfile()) }
    catch (error) { setAccessToken(null); setProfile(null); throw error }
  }, [])

  const value = useMemo(() => ({ profile, ready, login, logout }), [profile, ready, login, logout])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used inside AuthProvider')
  return value
}

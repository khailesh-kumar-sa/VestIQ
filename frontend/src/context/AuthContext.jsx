import React, { createContext, useContext, useEffect, useState } from 'react'
import api from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('vestiq_user')
      return saved ? JSON.parse(saved) : null
    } catch {
      return null
    }
  })
  const [token, setToken] = useState(() => localStorage.getItem('vestiq_token'))
  const [loading, setLoading] = useState(Boolean(localStorage.getItem('vestiq_token')))

  useEffect(() => {
    if (!token) {
      setLoading(false)
      return
    }
    api
      .get('/api/users/profile')
      .then((res) => {
        setUser(res.data)
        localStorage.setItem('vestiq_user', JSON.stringify(res.data))
      })
      .catch(() => {
        localStorage.removeItem('vestiq_token')
        localStorage.removeItem('vestiq_user')
        setToken(null)
        setUser(null)
      })
      .finally(() => setLoading(false))
  }, [token])

  const saveAuth = (authData) => {
    localStorage.setItem('vestiq_token', authData.access_token)
    localStorage.setItem('vestiq_user', JSON.stringify(authData.user))
    setToken(authData.access_token)
    setUser(authData.user)
  }

  const login = async (email, password) => {
    const res = await api.post('/api/auth/login', { email, password })
    saveAuth(res.data)
    return res.data.user
  }

  const register = async (full_name, email, password) => {
    const res = await api.post('/api/auth/register', { full_name, email, password })
    saveAuth(res.data)
    return res.data.user
  }

  const logout = async () => {
    try {
      if (token) {
        await api.post('/api/auth/logout')
      }
    } catch {
      // Ignore network errors on logout
    } finally {
      localStorage.removeItem('vestiq_token')
      localStorage.removeItem('vestiq_user')
      setToken(null)
      setUser(null)
    }
  }

  const refreshProfile = async () => {
    const res = await api.get('/api/users/profile')
    setUser(res.data)
    localStorage.setItem('vestiq_user', JSON.stringify(res.data))
    return res.data
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: Boolean(user && token),
        isAdmin: user?.role === 'admin',
        login,
        register,
        logout,
        refreshProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}

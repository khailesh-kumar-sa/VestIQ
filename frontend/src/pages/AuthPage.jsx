import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Lock, Shield, Sparkles, UserCheck } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export default function AuthPage() {
  const [mode, setMode] = useState('login')
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const { login, register } = useAuth()
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      if (mode === 'login') {
        const user = await login(email, password)
        navigate(user.role === 'admin' ? '/admin' : '/studio')
      } else {
        await register(fullName, email, password)
        navigate('/studio')
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Authentication failed. Please check your details.')
    } finally {
      setBusy(false)
    }
  }

  const quickLogin = async (demoEmail, demoPass) => {
    setError('')
    setBusy(true)
    try {
      const user = await login(demoEmail, demoPass)
      navigate(user.role === 'admin' ? '/admin' : '/studio')
    } catch (err) {
      setError(err.response?.data?.detail || 'Demo login failed.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-md px-4 py-16">
      <div className="border border-sand bg-white p-8">
        <div className="text-center">
          <p className="text-[11px] uppercase tracking-[0.24em] text-gold">VESTIQ Account</p>
          <h1 className="mt-2 font-display text-4xl text-ink">
            {mode === 'login' ? 'Welcome Back' : 'Create Your Atelier Profile'}
          </h1>
          <p className="mt-2 text-xs text-slate">
            Private access to AI fashion consultations, saved outfits, and virtual try-on history.
          </p>
        </div>

        <div className="mt-6 grid grid-cols-2 border border-sand bg-ivory p-1">
          <button
            type="button"
            onClick={() => {
              setMode('login')
              setError('')
            }}
            className={`py-2 text-xs uppercase tracking-[0.16em] transition-colors ${
              mode === 'login' ? 'bg-charcoal text-ivory' : 'text-slate hover:text-ink'
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => {
              setMode('register')
              setError('')
            }}
            className={`py-2 text-xs uppercase tracking-[0.16em] transition-colors ${
              mode === 'register' ? 'bg-charcoal text-ivory' : 'text-slate hover:text-ink'
            }`}
          >
            Register
          </button>
        </div>

        {error && (
          <div className="mt-4 border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          {mode === 'register' && (
            <div>
              <label className="block text-[11px] uppercase tracking-[0.16em] text-slate mb-1.5">
                Full Name
              </label>
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="e.g. Aria Mehta"
                className="vestiq-input"
              />
            </div>
          )}

          <div>
            <label className="block text-[11px] uppercase tracking-[0.16em] text-slate mb-1.5">
              Email Address
            </label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@example.com"
              className="vestiq-input"
            />
          </div>

          <div>
            <label className="block text-[11px] uppercase tracking-[0.16em] text-slate mb-1.5">
              Password
            </label>
            <input
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 6 characters"
              className="vestiq-input"
            />
          </div>

          <button type="submit" disabled={busy} className="vestiq-btn-primary w-full mt-2">
            <Lock className="h-3.5 w-3.5" />
            {busy ? 'Authenticating...' : mode === 'login' ? 'Sign In' : 'Create Account'}
          </button>
        </form>

        <div className="mt-8 border-t border-sand pt-6">
          <p className="text-[11px] uppercase tracking-[0.18em] text-taupe text-center mb-3">
            Instant Prototype Demo Access
          </p>
          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
            <button
              type="button"
              disabled={busy}
              onClick={() => quickLogin('customer@vestiq.demo', 'VestIQDemo2026!')}
              className="vestiq-btn-secondary py-2 px-3 text-[11px]"
            >
              <UserCheck className="h-3.5 w-3.5" />
              Demo Customer
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => quickLogin('admin@vestiq.demo', 'VestIQAdmin2026!')}
              className="vestiq-btn-secondary py-2 px-3 text-[11px]"
            >
              <Shield className="h-3.5 w-3.5 text-gold" />
              Demo Admin
            </button>
          </div>
          <div className="mt-3 text-[11px] text-taupe text-center space-y-0.5">
            <p>Customer: customer@vestiq.demo / VestIQDemo2026!</p>
            <p>Admin: admin@vestiq.demo / VestIQAdmin2026!</p>
          </div>
        </div>
      </div>
    </div>
  )
}

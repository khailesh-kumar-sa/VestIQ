import React, { useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { Menu, Shield, Sparkles, User, LogOut, X } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export default function Navbar() {
  const { user, isAuthenticated, isAdmin, logout } = useAuth()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)

  const handleLogout = async () => {
    await logout()
    setOpen(false)
    navigate('/')
  }

  const navClass = ({ isActive }) =>
    `text-xs uppercase tracking-[0.18em] transition-colors ${
      isActive ? 'text-ink font-semibold border-b border-charcoal pb-1' : 'text-slate hover:text-ink'
    }`

  return (
    <header className="sticky top-0 z-40 border-b border-sand/80 bg-ivory/95 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
        <Link to="/" className="flex flex-col">
          <span className="font-display text-2xl font-semibold tracking-[0.22em] text-ink">
            VESTIQ
          </span>
          <span className="text-[9px] uppercase tracking-[0.28em] text-taupe">
            Intelligence Meets Style
          </span>
        </Link>

        <nav className="hidden items-center gap-7 md:flex">
          <NavLink to="/" end className={navClass}>
            Atelier
          </NavLink>
          <NavLink to="/catalogue" className={navClass}>
            Catalogue
          </NavLink>
          <NavLink to="/studio" className={navClass}>
            AI Studio
          </NavLink>
          <NavLink to="/try-on" className={navClass}>
            Virtual Try-On
          </NavLink>
          {isAuthenticated && (
            <NavLink to="/dashboard" className={navClass}>
              Wardrobe
            </NavLink>
          )}
          {isAdmin && (
            <NavLink to="/admin" className={navClass}>
              Admin
            </NavLink>
          )}
        </nav>

        <div className="hidden items-center gap-3 md:flex">
          {isAuthenticated ? (
            <>
              <Link
                to="/dashboard"
                className="flex items-center gap-2 border border-sand bg-white px-3 py-1.5 text-xs text-charcoal hover:border-charcoal transition-colors"
              >
                {isAdmin ? <Shield className="h-3.5 w-3.5 text-gold" /> : <User className="h-3.5 w-3.5" />}
                <span className="max-w-[130px] truncate">{user.full_name}</span>
              </Link>
              <button
                onClick={handleLogout}
                className="flex items-center gap-1.5 px-3 py-1.5 text-xs uppercase tracking-[0.14em] text-slate hover:text-ink"
              >
                <LogOut className="h-3.5 w-3.5" />
                Logout
              </button>
            </>
          ) : (
            <>
              <Link to="/auth" className="vestiq-btn-secondary py-2 px-4">
                Sign In
              </Link>
              <Link to="/studio" className="vestiq-btn-primary py-2 px-4">
                <Sparkles className="h-3.5 w-3.5" />
                Get Started
              </Link>
            </>
          )}
        </div>

        <button
          onClick={() => setOpen(!open)}
          className="md:hidden p-2 text-charcoal"
          aria-label="Toggle Menu"
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {open && (
        <div className="border-t border-sand bg-ivory px-4 py-4 md:hidden">
          <div className="flex flex-col gap-3">
            <NavLink to="/" end onClick={() => setOpen(false)} className={navClass}>
              Atelier
            </NavLink>
            <NavLink to="/catalogue" onClick={() => setOpen(false)} className={navClass}>
              Catalogue
            </NavLink>
            <NavLink to="/studio" onClick={() => setOpen(false)} className={navClass}>
              AI Studio
            </NavLink>
            <NavLink to="/try-on" onClick={() => setOpen(false)} className={navClass}>
              Virtual Try-On
            </NavLink>
            {isAuthenticated && (
              <NavLink to="/dashboard" onClick={() => setOpen(false)} className={navClass}>
                Wardrobe
              </NavLink>
            )}
            {isAdmin && (
              <NavLink to="/admin" onClick={() => setOpen(false)} className={navClass}>
                Admin Panel
              </NavLink>
            )}
            <div className="mt-2 border-t border-sand pt-3">
              {isAuthenticated ? (
                <button onClick={handleLogout} className="vestiq-btn-secondary w-full">
                  Logout ({user.email})
                </button>
              ) : (
                <Link to="/auth" onClick={() => setOpen(false)} className="vestiq-btn-primary w-full">
                  Sign In / Register
                </Link>
              )}
            </div>
          </div>
        </div>
      )}
    </header>
  )
}

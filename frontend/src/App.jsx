import React from 'react'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Navbar from './components/Navbar'
import { AuthProvider } from './context/AuthContext'
import AdminPage from './pages/AdminPage'
import AuthPage from './pages/AuthPage'
import CataloguePage from './pages/CataloguePage'
import DashboardPage from './pages/DashboardPage'
import LandingPage from './pages/LandingPage'
import StudioPage from './pages/StudioPage'
import TryOnPage from './pages/TryOnPage'

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="flex min-h-screen flex-col bg-ivory text-ink">
          <Navbar />
          <main className="flex-1">
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/auth" element={<AuthPage />} />
              <Route path="/catalogue" element={<CataloguePage />} />
              <Route path="/studio" element={<StudioPage />} />
              <Route path="/try-on" element={<TryOnPage />} />
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/admin" element={<AdminPage />} />
            </Routes>
          </main>
          <footer className="border-t border-sand bg-white py-8 text-xs text-slate">
            <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 sm:flex-row sm:px-6 lg:px-8">
              <div>
                <span className="font-display text-lg tracking-[0.18em] text-ink">VESTIQ</span>
                <span className="ml-3 text-taupe">Intelligence Meets Style • Local Open-Source Research Prototype</span>
              </div>
              <div className="flex items-center gap-5 text-[11px] uppercase tracking-[0.14em]">
                <a href="/docs" target="_blank" rel="noreferrer" className="hover:text-ink">
                  API Docs
                </a>
                <span>Zero Paid APIs</span>
              </div>
            </div>
          </footer>
        </div>
      </BrowserRouter>
    </AuthProvider>
  )
}

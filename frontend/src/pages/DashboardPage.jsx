import React, { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Bookmark, Download, History, Save, Trash2, User, Wand2 } from 'lucide-react'
import api, { downloadProtectedFile } from '../api/client'
import AuthImage from '../components/AuthImage'
import { useAuth } from '../context/AuthContext'

export default function DashboardPage() {
  const { user, isAuthenticated, refreshProfile } = useAuth()
  const navigate = useNavigate()

  const [sessions, setSessions] = useState([])
  const [tryonJobs, setTryonJobs] = useState([])
  const [savedOutfits, setSavedOutfits] = useState([])
  const [loading, setLoading] = useState(true)

  // Profile form
  const [fullName, setFullName] = useState('')
  const [preferredSize, setPreferredSize] = useState('M')
  const [preferredStyle, setPreferredStyle] = useState('Modern Minimalist')
  const [skinTone, setSkinTone] = useState('')
  const [budgetMax, setBudgetMax] = useState('')
  const [savingProfile, setSavingProfile] = useState(false)
  const [profileNotice, setProfileNotice] = useState('')

  const loadData = async () => {
    setLoading(true)
    try {
      const [sessRes, savedRes] = await Promise.all([
        api.get('/api/users/sessions'),
        api.get('/api/users/saved-outfits'),
      ])
      setSessions(sessRes.data.recommendation_sessions || [])
      setTryonJobs(sessRes.data.tryon_jobs || [])
      setSavedOutfits(savedRes.data || [])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (!isAuthenticated) return
    setFullName(user?.full_name || '')
    setPreferredSize(user?.profile?.preferred_size || 'M')
    setPreferredStyle(user?.profile?.preferred_style || 'Modern Minimalist')
    setSkinTone(user?.profile?.skin_tone_category || '')
    setBudgetMax(user?.profile?.budget_max || '')
    loadData()
  }, [isAuthenticated])

  if (!isAuthenticated) {
    return (
      <div className="mx-auto max-w-xl px-4 py-20 text-center">
        <div className="border border-sand bg-white p-10">
          <h1 className="font-display text-3xl text-ink">Customer Wardrobe</h1>
          <p className="mt-2 text-sm text-slate">Please sign in to access your dashboard.</p>
          <Link to="/auth" className="vestiq-btn-primary mt-6">
            Sign In
          </Link>
        </div>
      </div>
    )
  }

  const handleSaveProfile = async (e) => {
    e.preventDefault()
    setSavingProfile(true)
    setProfileNotice('')
    try {
      await api.put('/api/users/profile', {
        full_name: fullName,
        preferred_size: preferredSize,
        preferred_style: preferredStyle,
        skin_tone_category: skinTone || null,
        budget_max: budgetMax ? Number(budgetMax) : null,
      })
      await refreshProfile()
      setProfileNotice('Profile preferences updated.')
    } catch {
      setProfileNotice('Failed to update profile.')
    } finally {
      setSavingProfile(false)
    }
  }

  const handleRemoveSaved = async (savedId) => {
    await api.delete(`/api/users/saved-outfits/${savedId}`)
    setSavedOutfits((prev) => prev.filter((item) => item.id !== savedId))
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8 space-y-12">
      <div className="border-b border-sand pb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-[11px] uppercase tracking-[0.24em] text-gold">Personal Wardrobe</p>
          <h1 className="mt-2 font-display text-4xl text-ink sm:text-5xl">
            {user?.full_name}
          </h1>
          <p className="mt-1 text-xs text-slate">{user?.email}</p>
        </div>
        <div className="flex gap-3">
          <Link to="/studio" className="vestiq-btn-primary">
            New Consultation
          </Link>
          <Link to="/try-on" className="vestiq-btn-secondary">
            Virtual Try-On
          </Link>
        </div>
      </div>

      {/* Profile + Stats */}
      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
        <form onSubmit={handleSaveProfile} className="border border-sand bg-white p-6 lg:col-span-5">
          <div className="flex items-center gap-2 text-xs uppercase tracking-[0.18em] text-gold">
            <User className="h-4 w-4" />
            Profile & Style Preferences
          </div>
          <div className="mt-5 space-y-4">
            <div>
              <label className="block text-[11px] uppercase tracking-[0.14em] text-slate mb-1">
                Full Name
              </label>
              <input
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="vestiq-input"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-[11px] uppercase tracking-[0.14em] text-slate mb-1">
                  Preferred Size
                </label>
                <select
                  value={preferredSize}
                  onChange={(e) => setPreferredSize(e.target.value)}
                  className="vestiq-input"
                >
                  {['XS', 'S', 'M', 'L', 'XL', 'XXL', 'Free Size'].map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-[0.14em] text-slate mb-1">
                  Max Budget ($)
                </label>
                <input
                  type="number"
                  value={budgetMax}
                  onChange={(e) => setBudgetMax(e.target.value)}
                  placeholder="Optional"
                  className="vestiq-input"
                />
              </div>
            </div>
            <div>
              <label className="block text-[11px] uppercase tracking-[0.14em] text-slate mb-1">
                Preferred Style
              </label>
              <input
                type="text"
                value={preferredStyle}
                onChange={(e) => setPreferredStyle(e.target.value)}
                className="vestiq-input"
              />
            </div>
            <div>
              <label className="block text-[11px] uppercase tracking-[0.14em] text-slate mb-1">
                Skin-Tone Category
              </label>
              <select
                value={skinTone}
                onChange={(e) => setSkinTone(e.target.value)}
                className="vestiq-input"
              >
                <option value="">Not set</option>
                {[
                  'Very Light / Fair',
                  'Light',
                  'Intermediate / Medium',
                  'Tan / Olive',
                  'Brown / Rich',
                  'Deep / Dark',
                ].map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>
            {profileNotice && <p className="text-xs text-emerald-700">{profileNotice}</p>}
            <button type="submit" disabled={savingProfile} className="vestiq-btn-primary w-full">
              <Save className="h-3.5 w-3.5" />
              {savingProfile ? 'Saving...' : 'Save Preferences'}
            </button>
          </div>
        </form>

        {/* Saved Outfits */}
        <div className="border border-sand bg-white p-6 lg:col-span-7">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs uppercase tracking-[0.18em] text-gold">
              <Bookmark className="h-4 w-4" />
              Saved Outfits ({savedOutfits.length})
            </div>
          </div>

          {loading ? (
            <div className="mt-4 h-48 animate-pulse bg-cream" />
          ) : savedOutfits.length === 0 ? (
            <div className="mt-6 border border-dashed border-sand bg-ivory p-8 text-center text-xs text-slate">
              No saved outfits yet. Bookmark garments from the catalogue, AI Studio, or Virtual Try-On.
            </div>
          ) : (
            <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
              {savedOutfits.map((item) => (
                <div key={item.id} className="flex gap-3 border border-sand bg-ivory p-3">
                  <img
                    src={item.product.image_url}
                    alt={item.product.name}
                    className="h-24 w-20 object-cover border border-sand bg-white"
                  />
                  <div className="flex flex-1 flex-col text-xs">
                    <p className="font-medium text-ink line-clamp-1">{item.product.name}</p>
                    <p className="text-slate mt-0.5">
                      {item.product.color} • Size {item.selected_size || 'M'}
                    </p>
                    <p className="font-semibold text-ink mt-1">${item.product.price.toFixed(2)}</p>
                    <div className="mt-auto flex items-center gap-2 pt-2">
                      <button
                        onClick={() =>
                          navigate(
                            item.tryon_job_id
                              ? `/try-on?jobId=${item.tryon_job_id}`
                              : `/try-on?productId=${item.product.id}`
                          )
                        }
                        className="underline text-ink"
                      >
                        {item.tryon_job_id ? 'View Try-On' : 'Try On'}
                      </button>
                      <button
                        onClick={() => handleRemoveSaved(item.id)}
                        className="ml-auto text-red-700 hover:underline flex items-center gap-1"
                      >
                        <Trash2 className="h-3 w-3" />
                        Remove
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Virtual Try-On History & Generated Images */}
      <section className="space-y-4">
        <div className="flex items-center gap-2 border-b border-sand pb-3 text-xs uppercase tracking-[0.18em] text-gold">
          <Wand2 className="h-4 w-4" />
          Virtual Try-On History & Generated Previews ({tryonJobs.length})
        </div>

        {tryonJobs.length === 0 ? (
          <div className="border border-sand bg-white p-8 text-center text-xs text-slate">
            No virtual try-on previews generated yet.
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {tryonJobs.map((job) => (
              <div key={job.id} className="vestiq-card flex flex-col overflow-hidden">
                {job.result_image_url ? (
                  <div className="aspect-[3/4] max-h-80 overflow-hidden bg-cream">
                    <AuthImage
                      src={job.result_image_url}
                      alt={job.product_name || job.product_id}
                      className="h-full w-full object-contain"
                    />
                  </div>
                ) : (
                  <div className="flex h-48 items-center justify-center bg-cream text-xs text-slate">
                    Status: {job.status}
                  </div>
                )}
                <div className="p-4 flex flex-1 flex-col text-xs">
                  <p className="text-[10px] uppercase tracking-[0.16em] text-taupe">
                    {job.provider_name} • Size {job.selected_size}
                  </p>
                  <h3 className="mt-1 font-display text-xl text-ink">
                    {job.product_name || job.product_id}
                  </h3>
                  <p className="mt-1 text-slate">
                    {new Date(job.created_at).toLocaleString()}
                  </p>
                  <div className="mt-auto flex gap-2 pt-4">
                    <Link
                      to={`/try-on?jobId=${job.id}`}
                      className="vestiq-btn-secondary flex-1 py-2 px-3 text-[10px]"
                    >
                      Compare
                    </Link>
                    {job.result_image_url && (
                      <button
                        type="button"
                        onClick={() =>
                          downloadProtectedFile(
                            `${job.result_image_url}?download=true`,
                            `vestiq_tryon_${job.id}.png`
                          )
                        }
                        className="vestiq-btn-primary py-2 px-3 text-[10px]"
                      >
                        <Download className="h-3 w-3" />
                        Download
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Previous Recommendation Sessions */}
      <section className="space-y-4">
        <div className="flex items-center gap-2 border-b border-sand pb-3 text-xs uppercase tracking-[0.18em] text-gold">
          <History className="h-4 w-4" />
          Previous AI Recommendation Sessions ({sessions.length})
        </div>

        {sessions.length === 0 ? (
          <div className="border border-sand bg-white p-8 text-center text-xs text-slate">
            No recommendation sessions recorded yet.
          </div>
        ) : (
          <div className="space-y-4">
            {sessions.map((sess) => (
              <div key={sess.id} className="border border-sand bg-white p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="text-[10px] uppercase tracking-[0.16em] text-taupe">
                      {new Date(sess.created_at).toLocaleString()} • {sess.id}
                    </span>
                    <h3 className="font-display text-2xl text-ink">
                      {sess.occasion}
                      {sess.theme ? ` — ${sess.theme}` : ''}
                    </h3>
                  </div>
                  <Link
                    to={`/studio?sessionId=${sess.id}`}
                    className="vestiq-btn-secondary py-2 px-4 text-[11px]"
                  >
                    Reopen Session
                  </Link>
                </div>
                <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
                  {(sess.recommendations || []).slice(0, 4).map((r) => (
                    <Link
                      key={r.product.id}
                      to={`/try-on?productId=${r.product.id}${
                        sess.image_id ? `&imageId=${sess.image_id}` : ''
                      }`}
                      className="border border-sand bg-ivory p-2 text-xs hover:border-charcoal"
                    >
                      <img
                        src={r.product.image_url}
                        alt={r.product.name}
                        className="aspect-[3/4] w-full object-cover bg-white"
                      />
                      <p className="mt-2 font-medium text-ink truncate">{r.product.name}</p>
                      <p className="text-[11px] text-taupe">{r.compatibility_score}% match</p>
                    </Link>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}

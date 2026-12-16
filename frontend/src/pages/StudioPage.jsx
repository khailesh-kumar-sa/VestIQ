import React, { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import {
  ArrowRight,
  Bookmark,
  Camera,
  Check,
  CheckCircle2,
  RefreshCw,
  Sliders,
  Sparkles,
  Trash2,
  Upload,
  Wand2,
} from 'lucide-react'
import api from '../api/client'
import AuthImage from '../components/AuthImage'
import { useAuth } from '../context/AuthContext'

const OCCASIONS = [
  'Casual',
  'Formal',
  'Office',
  'Wedding',
  'Party',
  'Traditional',
  'Ethnic',
  'Festive',
  'Custom occasion',
]

const CATEGORIES = [
  'All',
  'Shirts',
  'T-shirts',
  'Trousers',
  'Jeans',
  'Dresses',
  'Kurtis',
  'Sarees',
  'Ethnic wear',
  'Formal wear',
  'Party wear',
  'Wedding wear',
]

const STYLES = [
  'Any',
  'Modern Minimalist',
  'Classic Tailored',
  'Quiet Luxury',
  'Sleek Contemporary',
  'Artisanal Heritage',
  'Regal Traditional',
  'Resort Minimal',
  'Festive Classic',
]

const COLOR_CHIPS = [
  'Black',
  'White',
  'Ivory',
  'Navy',
  'Emerald',
  'Burgundy',
  'Crimson',
  'Blush Rose',
  'Champagne Gold',
  'Camel',
  'Sage Green',
  'Charcoal',
]

const SKIN_TONES = [
  'Very Light / Fair',
  'Light',
  'Intermediate / Medium',
  'Tan / Olive',
  'Brown / Rich',
  'Deep / Dark',
]

const SIZES = ['XS', 'S', 'M', 'L', 'XL', 'XXL', 'Free Size']

export default function StudioPage() {
  const { isAuthenticated, user } = useAuth()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()

  // Step 1 & 2: Image Upload + Analysis
  const [images, setImages] = useState([])
  const [activeImage, setActiveImage] = useState(null)
  const [consentGiven, setConsentGiven] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState('')
  const [skinToneSelection, setSkinToneSelection] = useState('')
  const [savingSkinTone, setSavingSkinTone] = useState(false)

  // Step 3: Occasion & Preferences
  const [occasion, setOccasion] = useState('Formal')
  const [customOccasion, setCustomOccasion] = useState('')
  const [theme, setTheme] = useState('')
  const [preferredCategory, setPreferredCategory] = useState('All')
  const [preferredColors, setPreferredColors] = useState([])
  const [preferredStyle, setPreferredStyle] = useState('Any')
  const [preferredSize, setPreferredSize] = useState('M')
  const [budgetMin, setBudgetMin] = useState('')
  const [budgetMax, setBudgetMax] = useState('')

  // Step 4: Recommendations
  const [recommending, setRecommending] = useState(false)
  const [recSession, setRecSession] = useState(null)
  const [recError, setRecError] = useState('')
  const [savedIds, setSavedIds] = useState(new Set())

  useEffect(() => {
    if (!isAuthenticated) return
    api.get('/api/images').then((res) => {
      const list = res.data || []
      setImages(list)
      if (list.length > 0) {
        setActiveImage(list[0])
        setSkinToneSelection(list[0].skin_tone_manual || list[0].skin_tone_estimated || '')
      }
    })
    if (user?.profile) {
      if (user.profile.preferred_size) setPreferredSize(user.profile.preferred_size)
      if (user.profile.preferred_style) setPreferredStyle(user.profile.preferred_style)
      if (user.profile.preferred_colors?.length) setPreferredColors(user.profile.preferred_colors)
      if (user.profile.skin_tone_category && !skinToneSelection) {
        setSkinToneSelection(user.profile.skin_tone_category)
      }
    }

    const sessionId = searchParams.get('sessionId')
    if (sessionId) {
      api
        .get(`/api/recommendations/${sessionId}`)
        .then((res) => setRecSession(res.data))
        .catch(() => {})
    }
  }, [isAuthenticated])

  if (!isAuthenticated) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-20 text-center">
        <div className="border border-sand bg-white p-10">
          <Sparkles className="mx-auto h-8 w-8 text-gold" />
          <h1 className="mt-4 font-display text-4xl text-ink">VESTIQ AI Styling Studio</h1>
          <p className="mt-3 text-sm text-slate">
            Please sign in or register to upload photographs privately, receive personalized
            recommendations, and launch virtual try-on.
          </p>
          <Link to="/auth" className="vestiq-btn-primary mt-6">
            Sign In or Use Demo Account
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </div>
    )
  }

  const handleFileUpload = async (file) => {
    if (!file) return
    if (!consentGiven) {
      setUploadError('Please confirm explicit consent before uploading and analyzing your photo.')
      return
    }
    const ext = file.name.split('.').pop()?.toLowerCase()
    if (!['jpg', 'jpeg', 'png', 'webp'].includes(ext)) {
      setUploadError('Unsupported format. Please upload JPG, PNG, or WEBP.')
      return
    }
    if (file.size > 10 * 1024 * 1024) {
      setUploadError('File exceeds 10 MB limit.')
      return
    }

    setUploadError('')
    setUploading(true)
    setUploadProgress(15)
    const form = new FormData()
    form.append('file', file)
    form.append('consent_given', 'true')

    try {
      const res = await api.post('/api/images/upload', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (evt) => {
          if (evt.total) {
            setUploadProgress(Math.min(90, Math.round((evt.loaded / evt.total) * 90)))
          }
        },
      })
      setUploadProgress(100)
      const created = res.data
      setImages((prev) => [created, ...prev])
      setActiveImage(created)
      setSkinToneSelection(created.skin_tone_manual || created.skin_tone_estimated || '')
    } catch (err) {
      setUploadError(err.response?.data?.detail || 'Upload failed.')
    } finally {
      setUploading(false)
    }
  }

  const handleLoadDemoPortrait = async (variant) => {
    if (!consentGiven) {
      setUploadError('Please check the explicit consent box first to analyze a demo portrait.')
      return
    }
    setUploadError('')
    setUploading(true)
    setUploadProgress(40)
    const form = new FormData()
    form.append('variant', variant)
    form.append('consent_given', 'true')
    try {
      const res = await api.post('/api/images/demo-portrait', form)
      setUploadProgress(100)
      const created = res.data
      setImages((prev) => [created, ...prev])
      setActiveImage(created)
      setSkinToneSelection(created.skin_tone_manual || created.skin_tone_estimated || '')
    } catch (err) {
      setUploadError(err.response?.data?.detail || 'Could not load demo portrait.')
    } finally {
      setUploading(false)
    }
  }

  const handleDeleteImage = async (imgId) => {
    try {
      await api.delete(`/api/images/${imgId}`)
      const remaining = images.filter((i) => i.id !== imgId)
      setImages(remaining)
      if (activeImage?.id === imgId) {
        const next = remaining[0] || null
        setActiveImage(next)
        setSkinToneSelection(next ? next.skin_tone_manual || next.skin_tone_estimated || '' : '')
      }
    } catch (err) {
      setUploadError(err.response?.data?.detail || 'Failed to delete image.')
    }
  }

  const handleSkinToneOverride = async (newTone) => {
    setSkinToneSelection(newTone)
    if (!activeImage) return
    setSavingSkinTone(true)
    try {
      const res = await api.put(`/api/images/${activeImage.id}/analysis`, {
        skin_tone_manual: newTone,
      })
      setActiveImage(res.data)
      setImages((prev) => prev.map((i) => (i.id === res.data.id ? res.data : i)))
    } catch {
      // ignore
    } finally {
      setSavingSkinTone(false)
    }
  }

  const toggleColor = (col) => {
    setPreferredColors((prev) =>
      prev.includes(col) ? prev.filter((c) => c !== col) : [...prev, col]
    )
  }

  const handleGenerateRecommendations = async (e) => {
    e.preventDefault()
    setRecError('')
    const effectiveOccasion =
      occasion === 'Custom occasion' ? customOccasion.trim() || 'Smart Casual' : occasion

    setRecommending(true)
    try {
      const res = await api.post('/api/recommendations', {
        image_id: activeImage?.id || null,
        occasion: effectiveOccasion,
        theme: theme.trim() || null,
        preferred_category: preferredCategory === 'All' ? null : preferredCategory,
        preferred_colors: preferredColors,
        preferred_style: preferredStyle === 'Any' ? null : preferredStyle,
        preferred_size: preferredSize,
        budget_min: budgetMin ? Number(budgetMin) : null,
        budget_max: budgetMax ? Number(budgetMax) : null,
        skin_tone_override: skinToneSelection || null,
        top_k: 8,
      })
      setRecSession(res.data)
      setTimeout(() => {
        document.getElementById('recommendation-results')?.scrollIntoView({ behavior: 'smooth' })
      }, 100)
    } catch (err) {
      setRecError(err.response?.data?.detail || 'Failed to generate recommendations.')
    } finally {
      setRecommending(false)
    }
  }

  const handleSaveOutfit = async (product) => {
    try {
      await api.post('/api/users/saved-outfits', {
        product_id: product.id,
        selected_size: preferredSize,
      })
      setSavedIds((prev) => new Set(prev).add(product.id))
    } catch {
      // ignore
    }
  }

  const handleSelectOutfitForTryOn = (product) => {
    const params = new URLSearchParams()
    params.set('productId', product.id)
    if (activeImage?.id) params.set('imageId', activeImage.id)
    if (preferredSize && product.available_sizes.includes(preferredSize)) {
      params.set('size', preferredSize)
    } else if (product.available_sizes?.length) {
      params.set('size', product.available_sizes[0])
    }
    navigate(`/try-on?${params.toString()}`)
  }

  const analysis = activeImage?.analysis_json || {}

  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8 space-y-12">
      {/* Header */}
      <div className="border-b border-sand pb-6">
        <p className="text-[11px] uppercase tracking-[0.24em] text-gold">Guided Consultation</p>
        <h1 className="mt-2 font-display text-4xl text-ink sm:text-5xl">
          AI Fashion Studio
        </h1>
        <p className="mt-2 text-sm text-slate">
          Upload your photograph, review objective visual analysis, specify occasion & styling
          preferences, and launch virtual try-on on recommended garments.
        </p>
      </div>

      {/* SECTION 1 & 2: UPLOAD & VISUAL ANALYSIS */}
      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
        {/* Upload Card */}
        <div className="border border-sand bg-white p-6 lg:col-span-5">
          <div className="flex items-center justify-between">
            <span className="text-[11px] uppercase tracking-[0.2em] text-gold">
              Step 01 • Photograph Upload
            </span>
            <Camera className="h-4 w-4 text-slate" />
          </div>
          <h2 className="mt-2 font-display text-2xl text-ink">Customer Portrait</h2>

          <label className="mt-4 flex items-start gap-2.5 border border-sand bg-ivory p-3 text-xs text-slate cursor-pointer">
            <input
              type="checkbox"
              checked={consentGiven}
              onChange={(e) => setConsentGiven(e.target.checked)}
              className="mt-0.5 accent-charcoal"
            />
            <span>
              <strong className="text-ink">Explicit Consent:</strong> I consent to VESTIQ
              processing this photograph locally for visual characteristics extraction and virtual
              try-on previews. Images remain private and deletable.
            </span>
          </label>

          {uploadError && (
            <div className="mt-3 border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
              {uploadError}
            </div>
          )}

          {activeImage ? (
            <div className="mt-4">
              <div className="relative aspect-[3/4] max-h-[380px] w-full overflow-hidden border border-sand bg-cream">
                <AuthImage
                  src={activeImage.image_url}
                  alt="Customer Portrait"
                  className="h-full w-full object-contain"
                />
              </div>
              <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
                <label className="vestiq-btn-secondary cursor-pointer py-2 px-3 text-[11px]">
                  <RefreshCw className="h-3.5 w-3.5" />
                  Replace Photo
                  <input
                    type="file"
                    accept=".jpg,.jpeg,.png,.webp"
                    className="hidden"
                    onChange={(e) => handleFileUpload(e.target.files?.[0])}
                  />
                </label>
                <button
                  type="button"
                  onClick={() => handleDeleteImage(activeImage.id)}
                  className="inline-flex items-center gap-1.5 border border-red-200 px-3 py-2 text-[11px] uppercase tracking-[0.14em] text-red-700 hover:bg-red-50"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Delete
                </button>
              </div>
            </div>
          ) : (
            <label className="mt-4 flex flex-col items-center justify-center border border-dashed border-charcoal/30 bg-ivory p-10 text-center cursor-pointer hover:bg-cream/60 transition-colors">
              <Upload className="h-7 w-7 text-slate" />
              <p className="mt-3 text-sm font-medium text-ink">
                Click to upload portrait (JPG, PNG, WEBP)
              </p>
              <p className="mt-1 text-xs text-taupe">Max 10 MB • Minimum 128×128 px</p>
              <input
                type="file"
                accept=".jpg,.jpeg,.png,.webp"
                className="hidden"
                onChange={(e) => handleFileUpload(e.target.files?.[0])}
              />
            </label>
          )}

          {uploading && (
            <div className="mt-3">
              <div className="h-1.5 w-full bg-sand">
                <div
                  className="h-full bg-charcoal transition-all duration-300"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
              <p className="mt-1 text-[11px] text-slate">
                Uploading & running local CV analysis... {uploadProgress}%
              </p>
            </div>
          )}

          <div className="mt-5 border-t border-sand pt-4">
            <p className="text-[11px] uppercase tracking-[0.16em] text-taupe mb-2">
              Or Load Synthetic Demo Portrait
            </p>
            <div className="grid grid-cols-3 gap-2">
              {[
                { key: 'light', label: 'Light Tone' },
                { key: 'medium', label: 'Medium Tone' },
                { key: 'rich', label: 'Rich Tone' },
              ].map((d) => (
                <button
                  key={d.key}
                  type="button"
                  disabled={uploading}
                  onClick={() => handleLoadDemoPortrait(d.key)}
                  className="border border-sand bg-ivory py-2 text-[11px] text-charcoal hover:border-charcoal"
                >
                  {d.label}
                </button>
              ))}
            </div>
          </div>

          {images.length > 1 && (
            <div className="mt-4 border-t border-sand pt-3">
              <p className="text-[11px] uppercase tracking-[0.16em] text-taupe mb-2">
                Previous Uploads ({images.length})
              </p>
              <div className="flex gap-2 overflow-x-auto pb-1">
                {images.map((im) => (
                  <button
                    key={im.id}
                    type="button"
                    onClick={() => {
                      setActiveImage(im)
                      setSkinToneSelection(im.skin_tone_manual || im.skin_tone_estimated || '')
                    }}
                    className={`h-14 w-12 flex-shrink-0 overflow-hidden border ${
                      activeImage?.id === im.id ? 'border-charcoal ring-1 ring-charcoal' : 'border-sand'
                    }`}
                  >
                    <AuthImage src={im.image_url} alt={im.original_filename} className="h-full w-full object-cover" />
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Visual Analysis Card */}
        <div className="border border-sand bg-white p-6 lg:col-span-7 flex flex-col">
          <div className="flex items-center justify-between">
            <span className="text-[11px] uppercase tracking-[0.2em] text-gold">
              Step 02 • Computer Vision Analysis
            </span>
            <Sliders className="h-4 w-4 text-slate" />
          </div>
          <h2 className="mt-2 font-display text-2xl text-ink">
            Objective Visual Characteristics
          </h2>
          <p className="mt-1 text-xs text-slate">
            Extracted locally using MediaPipe Pose + Segmentation and CIE L*a*b* ITA° colorimetry.
            You may manually refine your skin-tone category below.
          </p>

          {activeImage ? (
            <div className="mt-5 space-y-5 flex-1">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="border border-sand bg-ivory p-4">
                  <p className="text-[10px] uppercase tracking-[0.16em] text-taupe">
                    Estimated Skin-Tone Category
                  </p>
                  <p className="mt-1 text-base font-medium text-ink">
                    {activeImage.skin_tone_estimated || 'Manual Selection Recommended'}
                  </p>
                  <p className="mt-1 text-[11px] text-slate">
                    Undertone: <strong>{analysis.undertone || 'Neutral'}</strong> • ITA°:{' '}
                    {analysis.ita_angle_degrees ?? '—'}
                  </p>
                </div>

                <div className="border border-sand bg-ivory p-4">
                  <p className="text-[10px] uppercase tracking-[0.16em] text-taupe">
                    Framing & Pose Readiness
                  </p>
                  <p className="mt-1 text-base font-medium text-ink">
                    {analysis.framing_type || 'Standard Studio Framing'}
                  </p>
                  <p className="mt-1 text-[11px] text-slate">
                    {analysis.tryon_readiness || 'Ready'} ({analysis.foreground_coverage_percent ?? 0}% subject)
                  </p>
                </div>

                <div className="border border-sand bg-ivory p-4">
                  <p className="text-[10px] uppercase tracking-[0.16em] text-taupe">
                    Lighting Assessment
                  </p>
                  <p className="mt-1 text-sm font-medium text-ink">
                    {analysis.lighting_assessment || 'Balanced'}
                  </p>
                  <p className="mt-1 text-[11px] text-slate">
                    Pose Engine: {analysis.pose_engine || 'cv_fallback'}
                  </p>
                </div>

                <div className="border border-sand bg-ivory p-4">
                  <p className="text-[10px] uppercase tracking-[0.16em] text-taupe">
                    Current Outfit Tone
                  </p>
                  <p className="mt-1 text-sm font-medium text-ink">
                    {analysis.current_outfit_color_family || 'Neutral'}
                  </p>
                  <p className="mt-1 text-[11px] text-slate">
                    Resolution: {activeImage.width}×{activeImage.height} px
                  </p>
                </div>
              </div>

              {/* Manual Skin-Tone Correction */}
              <div className="border border-sand p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <label className="text-xs font-medium text-ink">
                      Manual Skin-Tone Selection / Correction
                    </label>
                    <p className="text-[11px] text-slate">
                      Override automated ITA° estimation anytime before generating recommendations.
                    </p>
                  </div>
                  {savingSkinTone && (
                    <span className="text-[11px] text-gold">Saving...</span>
                  )}
                </div>
                <div className="mt-3 flex flex-wrap gap-2">
                  {SKIN_TONES.map((tone) => (
                    <button
                      key={tone}
                      type="button"
                      onClick={() => handleSkinToneOverride(tone)}
                      className={`px-3 py-1.5 text-xs border transition-colors ${
                        skinToneSelection === tone
                          ? 'border-charcoal bg-charcoal text-ivory'
                          : 'border-sand bg-white text-slate hover:border-charcoal/50'
                      }`}
                    >
                      {tone}
                    </button>
                  ))}
                </div>
              </div>

              {analysis.recommended_color_palette?.length > 0 && (
                <div>
                  <p className="text-[11px] uppercase tracking-[0.16em] text-taupe mb-2">
                    Complementary Palette Suggestions
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {analysis.recommended_color_palette.map((c) => (
                      <span key={c} className="border border-sand bg-cream px-3 py-1 text-xs text-ink">
                        {c}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <p className="text-[11px] text-taupe italic border-t border-sand pt-3">
                {analysis.ethical_notice ||
                  'VESTIQ reports strictly geometric and colorimetric attributes without subjective attractiveness scoring.'}
              </p>
            </div>
          ) : (
            <div className="mt-6 flex flex-1 flex-col items-center justify-center border border-dashed border-sand bg-ivory p-8 text-center">
              <p className="text-sm text-slate">
                Upload a photograph on the left (or load a synthetic demo portrait) to view live
                visual analysis, or manually choose your skin tone below to get recommendations.
              </p>
              <div className="mt-4 flex flex-wrap justify-center gap-2">
                {SKIN_TONES.map((tone) => (
                  <button
                    key={tone}
                    type="button"
                    onClick={() => setSkinToneSelection(tone)}
                    className={`px-3 py-1.5 text-xs border ${
                      skinToneSelection === tone
                        ? 'border-charcoal bg-charcoal text-ivory'
                        : 'border-sand bg-white text-slate'
                    }`}
                  >
                    {tone}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* SECTION 3: OCCASION & PREFERENCES */}
      <form onSubmit={handleGenerateRecommendations} className="border border-sand bg-white p-6 sm:p-8">
        <span className="text-[11px] uppercase tracking-[0.2em] text-gold">
          Step 03 • Occasion & Style Preferences
        </span>
        <h2 className="mt-2 font-display text-3xl text-ink">Curate Your Brief</h2>

        <div className="mt-6">
          <label className="block text-[11px] uppercase tracking-[0.16em] text-slate mb-2.5">
            Select Occasion
          </label>
          <div className="flex flex-wrap gap-2">
            {OCCASIONS.map((occ) => (
              <button
                key={occ}
                type="button"
                onClick={() => setOccasion(occ)}
                className={`px-4 py-2 text-xs uppercase tracking-[0.14em] border transition-colors ${
                  occasion === occ
                    ? 'border-charcoal bg-charcoal text-ivory'
                    : 'border-sand bg-ivory text-slate hover:border-charcoal/50'
                }`}
              >
                {occ}
              </button>
            ))}
          </div>
          {occasion === 'Custom occasion' && (
            <input
              type="text"
              value={customOccasion}
              onChange={(e) => setCustomOccasion(e.target.value)}
              placeholder="Describe your custom occasion (e.g., Art Gallery Opening, Brunch)"
              className="vestiq-input mt-3 max-w-md"
              required
            />
          )}
        </div>

        <div className="mt-6 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="block text-[11px] uppercase tracking-[0.16em] text-slate mb-1.5">
              Theme / Dress Code (Optional)
            </label>
            <input
              type="text"
              value={theme}
              onChange={(e) => setTheme(e.target.value)}
              placeholder="e.g. Sunset Cocktail, Black Tie"
              className="vestiq-input"
            />
          </div>

          <div>
            <label className="block text-[11px] uppercase tracking-[0.16em] text-slate mb-1.5">
              Clothing Category
            </label>
            <select
              value={preferredCategory}
              onChange={(e) => setPreferredCategory(e.target.value)}
              className="vestiq-input"
            >
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-[11px] uppercase tracking-[0.16em] text-slate mb-1.5">
              Preferred Style
            </label>
            <select
              value={preferredStyle}
              onChange={(e) => setPreferredStyle(e.target.value)}
              className="vestiq-input"
            >
              {STYLES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-[11px] uppercase tracking-[0.16em] text-slate mb-1.5">
              Preferred Size
            </label>
            <select
              value={preferredSize}
              onChange={(e) => setPreferredSize(e.target.value)}
              className="vestiq-input"
            >
              {SIZES.map((sz) => (
                <option key={sz} value={sz}>
                  {sz}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="lg:col-span-8">
            <label className="block text-[11px] uppercase tracking-[0.16em] text-slate mb-2">
              Preferred Colours
            </label>
            <div className="flex flex-wrap gap-2">
              {COLOR_CHIPS.map((col) => (
                <button
                  key={col}
                  type="button"
                  onClick={() => toggleColor(col)}
                  className={`px-3 py-1.5 text-xs border transition-colors ${
                    preferredColors.includes(col)
                      ? 'border-charcoal bg-charcoal text-ivory'
                      : 'border-sand bg-white text-slate hover:border-charcoal/40'
                  }`}
                >
                  {col}
                </button>
              ))}
            </div>
          </div>

          <div className="lg:col-span-4">
            <label className="block text-[11px] uppercase tracking-[0.16em] text-slate mb-2">
              Optional Budget Range ($)
            </label>
            <div className="grid grid-cols-2 gap-3">
              <input
                type="number"
                min="0"
                value={budgetMin}
                onChange={(e) => setBudgetMin(e.target.value)}
                placeholder="Min $"
                className="vestiq-input"
              />
              <input
                type="number"
                min="0"
                value={budgetMax}
                onChange={(e) => setBudgetMax(e.target.value)}
                placeholder="Max $"
                className="vestiq-input"
              />
            </div>
          </div>
        </div>

        {recError && (
          <div className="mt-4 border border-red-200 bg-red-50 px-4 py-2.5 text-xs text-red-700">
            {recError}
          </div>
        )}

        <div className="mt-8 flex flex-wrap items-center justify-between gap-4 border-t border-sand pt-6">
          <p className="text-xs text-taupe">
            Recommendations are filtered strictly against live in-stock SQLite catalogue products.
          </p>
          <button type="submit" disabled={recommending} className="vestiq-btn-primary">
            <Sparkles className="h-4 w-4" />
            {recommending ? 'Analyzing & Ranking Catalogue...' : 'Generate AI Recommendations'}
          </button>
        </div>
      </form>

      {/* SECTION 4: RECOMMENDATION RESULTS */}
      {recSession && (
        <section id="recommendation-results" className="space-y-6">
          <div className="flex flex-col justify-between gap-3 border-b border-sand pb-4 sm:flex-row sm:items-end">
            <div>
              <span className="text-[11px] uppercase tracking-[0.2em] text-gold">
                Step 04 • Ranked Recommendations
              </span>
              <h2 className="mt-1 font-display text-3xl text-ink">
                Curated for {recSession.occasion}
              </h2>
              <p className="mt-1 text-xs text-slate">
                Session <code className="bg-cream px-1.5 py-0.5">{recSession.id}</code> • Engine:{' '}
                {recSession.engine_metadata?.embedding_backend || 'Hybrid'} • Checked{' '}
                {recSession.engine_metadata?.total_catalogue_checked ?? 0} available items
              </p>
            </div>
            {recSession.engine_metadata?.relaxed_filters?.length > 0 && (
              <span className="border border-sand bg-cream px-3 py-1 text-[11px] text-slate">
                Filters broadened slightly to ensure matching options
              </span>
            )}
          </div>

          <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
            {recSession.recommendations.map((rec) => {
              const p = rec.product
              return (
                <div key={p.id} className="vestiq-card grid grid-cols-1 overflow-hidden sm:grid-cols-12">
                  <div className="relative aspect-[3/4] bg-cream sm:col-span-5">
                    <img
                      src={p.image_url}
                      alt={p.name}
                      className="h-full w-full object-cover"
                    />
                    <div className="absolute left-2.5 top-2.5 flex flex-col gap-1">
                      <span className="bg-charcoal px-2 py-0.5 text-[10px] font-medium text-ivory">
                        #{rec.rank_position} • {rec.compatibility_score}% Match
                      </span>
                      {p.is_demo_data && (
                        <span className="bg-white/90 px-2 py-0.5 text-[9px] uppercase tracking-[0.14em] text-ink">
                          DEMO DATA
                        </span>
                      )}
                    </div>
                  </div>

                  <div className="flex flex-col p-5 sm:col-span-7">
                    <div className="flex items-center justify-between text-[10px] uppercase tracking-[0.16em] text-taupe">
                      <span>{p.category}</span>
                      <span>{p.id}</span>
                    </div>
                    <h3 className="mt-1 font-display text-2xl text-ink">{p.name}</h3>
                    <p className="mt-1 text-sm font-semibold text-ink">${p.price.toFixed(2)}</p>

                    <div className="mt-2 space-y-1 text-xs text-slate">
                      <p>
                        <strong className="text-ink">Colour & Fabric:</strong> {p.color} • {p.fabric}
                      </p>
                      <p>
                        <strong className="text-ink">Occasion Suitability:</strong> {p.occasion}
                      </p>
                      <p>
                        <strong className="text-ink">Available Sizes:</strong>{' '}
                        {p.available_sizes.join(', ')}
                      </p>
                    </div>

                    <div className="mt-3 border-l-2 border-gold bg-ivory p-2.5 text-xs leading-relaxed text-ink">
                      {rec.explanation}
                    </div>

                    <div className="mt-auto flex flex-wrap items-center gap-2 pt-4">
                      <button
                        type="button"
                        onClick={() => handleSelectOutfitForTryOn(p)}
                        className="vestiq-btn-primary flex-1 py-2.5 px-4 text-[11px]"
                      >
                        <Wand2 className="h-3.5 w-3.5" />
                        Select Outfit & Try On
                      </button>
                      <button
                        type="button"
                        onClick={() => handleSaveOutfit(p)}
                        className="vestiq-btn-secondary py-2.5 px-3 text-[11px]"
                        title="Save Outfit"
                      >
                        {savedIds.has(p.id) ? (
                          <CheckCircle2 className="h-4 w-4 text-emerald-700" />
                        ) : (
                          <Bookmark className="h-4 w-4" />
                        )}
                      </button>
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        </section>
      )}
    </div>
  )
}

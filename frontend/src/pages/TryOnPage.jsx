import React, { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import {
  AlertCircle,
  ArrowRight,
  Bookmark,
  Check,
  Download,
  Layers,
  RefreshCw,
  Sparkles,
  Wand2,
} from 'lucide-react'
import api, { downloadProtectedFile } from '../api/client'
import AuthImage from '../components/AuthImage'
import { useAuth } from '../context/AuthContext'

const POSES = [
  { id: 'standing', label: 'Standing' },
  { id: 'walkingforward', label: 'Walking' },
  { id: 'crossedarms', label: 'Crossed Arms' },
  { id: 'handinpocket', label: 'Hand in Pocket' },
]

const SCENES = [
  { id: 'studio', label: 'Minimalist Studio' },
  { id: 'street', label: 'Editorial Street' },
  { id: 'cafe', label: 'Atelier Café' },
  { id: 'beach', label: 'Coastal Daylight' },
  { id: 'sunset', label: 'Golden Sunset' },
]

export default function TryOnPage() {
  const { isAuthenticated } = useAuth()
  const [searchParams] = useSearchParams()

  const [images, setImages] = useState([])
  const [products, setProducts] = useState([])
  const [outfitCategoryFilter, setOutfitCategoryFilter] = useState('All')
  const [selectedImageId, setSelectedImageId] = useState(searchParams.get('imageId') || '')
  const [selectedProductId, setSelectedProductId] = useState(searchParams.get('productId') || '')
  const [selectedSize, setSelectedSize] = useState(searchParams.get('size') || '')

  const [capabilities, setCapabilities] = useState(null)
  const [selectedProvider, setSelectedProvider] = useState('')
  const [selectedPose, setSelectedPose] = useState('standing')
  const [selectedScene, setSelectedScene] = useState('studio')

  const [job, setJob] = useState(null)
  const [generating, setGenerating] = useState(false)
  const [promoting, setPromoting] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [viewMode, setViewMode] = useState('comparison') // 'comparison' | 'slider' | 'result'
  const [sliderPos, setSliderPos] = useState(50)
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    api
      .get('/api/virtual-tryon/capabilities')
      .then((res) => {
        setCapabilities(res.data)
        setSelectedProvider(res.data.active_provider || 'photoroom')
      })
      .catch(() => {})
    api.get('/api/products?available_only=true').then((res) => {
      const items = res.data.items || []
      setProducts(items)
      if (!selectedProductId && items.length > 0) {
        setSelectedProductId(items[0].id)
        setSelectedSize(items[0].available_sizes?.[0] || 'M')
      }
    })
  }, [])

  useEffect(() => {
    if (!isAuthenticated) return
    api.get('/api/images').then((res) => {
      const list = res.data || []
      setImages(list)
      if (!selectedImageId && list.length > 0) {
        setSelectedImageId(list[0].id)
      }
    })

    const jobIdParam = searchParams.get('jobId')
    if (jobIdParam) {
      api
        .get(`/api/virtual-tryon/${jobIdParam}`)
        .then((res) => {
          setJob(res.data)
          if (res.data.image_id) setSelectedImageId(res.data.image_id)
          if (res.data.product_id) setSelectedProductId(res.data.product_id)
          if (res.data.selected_size) setSelectedSize(res.data.selected_size)
          if (res.data.provider_name) setSelectedProvider(res.data.provider_name)
        })
        .catch(() => {})
    }
  }, [isAuthenticated])

  const activeProduct = products.find((p) => p.id === selectedProductId)
  const activeImage = images.find((i) => i.id === selectedImageId)

  useEffect(() => {
    if (activeProduct && (!selectedSize || !activeProduct.available_sizes.includes(selectedSize))) {
      setSelectedSize(activeProduct.available_sizes?.[0] || 'M')
    }
  }, [selectedProductId, products])

  if (!isAuthenticated) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-20 text-center">
        <div className="border border-sand bg-white p-10">
          <Wand2 className="mx-auto h-8 w-8 text-gold" />
          <h1 className="mt-4 font-display text-4xl text-ink">Virtual Try-On Studio</h1>
          <p className="mt-3 text-sm text-slate">
            Sign in to preview selected garments directly on your uploaded photograph using
            PhotoRoom Virtual Model AI or local CPU Pose-Warp.
          </p>
          <Link to="/auth" className="vestiq-btn-primary mt-6">
            Sign In / Demo Access
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </div>
    )
  }

  const runTryOn = async (overrideProductId = null, overrideSize = null) => {
    const pid = overrideProductId || selectedProductId
    const prod = products.find((p) => p.id === pid)
    const sz =
      overrideSize ||
      (prod && prod.available_sizes.includes(selectedSize)
        ? selectedSize
        : prod?.available_sizes?.[0] || 'M')

    if (!selectedImageId) {
      setError('Please upload or select a customer photograph in AI Studio first.')
      return
    }
    if (!pid) {
      setError('Please select an in-stock catalogue garment.')
      return
    }
    setError('')
    setNotice('')
    setSaved(false)
    setGenerating(true)
    try {
      const res = await api.post('/api/virtual-tryon', {
        image_id: selectedImageId,
        product_id: pid,
        selected_size: sz,
        provider: selectedProvider || null,
        pose: selectedPose,
        scene: selectedScene,
      })
      setJob(res.data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Virtual try-on failed.')
    } finally {
      setGenerating(false)
    }
  }

  const handleUseResultAsBase = async () => {
    if (!job) return
    setPromoting(true)
    setError('')
    setNotice('')
    try {
      const res = await api.post(`/api/virtual-tryon/${job.id}/use-as-portrait`)
      const created = res.data
      setImages((prev) => [created, ...prev])
      setSelectedImageId(created.id)
      setNotice('Updated base portrait! Select any new garment below to change or layer outfits.')
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not use try-on result as base portrait.')
    } finally {
      setPromoting(false)
    }
  }

  const handleSaveResult = async () => {
    if (!job) return
    try {
      await api.post('/api/users/saved-outfits', {
        product_id: job.product_id,
        tryon_job_id: job.id,
        selected_size: job.selected_size,
      })
      setSaved(true)
    } catch {
      // ignore
    }
  }

  const categories = ['All', ...Array.from(new Set(products.map((p) => p.category)))]
  const quickOutfits =
    outfitCategoryFilter === 'All'
      ? products
      : products.filter((p) => p.category === outfitCategoryFilter)

  const availableProviders = (capabilities?.providers || []).filter(
    (p) => p.available_on_this_host
  )
  const isPhotoRoom = selectedProvider.startsWith('photoroom')

  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8 space-y-8">
      <div className="flex flex-col justify-between gap-4 border-b border-sand pb-6 md:flex-row md:items-end">
        <div>
          <p className="text-[11px] uppercase tracking-[0.24em] text-gold">Virtual Fitting Room</p>
          <h1 className="mt-2 font-display text-4xl text-ink sm:text-5xl">Virtual Try-On</h1>
          <p className="mt-2 text-sm text-slate">
            Switch outfits, select your size, customize pose & scene, and preview with PhotoRoom
            Virtual Model AI or local CPU Pose-Warp.
          </p>
        </div>
        {capabilities && (
          <div className="border border-sand bg-white px-4 py-2.5 text-xs text-slate">
            Engine: <strong className="text-ink">{selectedProvider || capabilities.active_provider}</strong>
          </div>
        )}
      </div>

      {error && (
        <div className="flex items-center gap-2 border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-700">
          <AlertCircle className="h-4 w-4 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {notice && (
        <div className="flex items-center gap-2 border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs text-emerald-800">
          <Check className="h-4 w-4 flex-shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
        {/* Controls Column */}
        <div className="space-y-6 lg:col-span-4">
          {/* 1. Customer Photo */}
          <div className="border border-sand bg-white p-5">
            <div className="flex items-center justify-between mb-3">
              <span className="text-[11px] uppercase tracking-[0.18em] text-taupe">
                1. Customer Photograph
              </span>
              <Link to="/studio" className="text-[11px] underline text-ink">
                Upload / Change
              </Link>
            </div>
            {images.length === 0 ? (
              <div className="border border-dashed border-sand bg-ivory p-6 text-center text-xs text-slate">
                No portraits uploaded yet.{' '}
                <Link to="/studio" className="underline font-medium text-ink">
                  Go to AI Studio
                </Link>
              </div>
            ) : (
              <>
                <select
                  value={selectedImageId}
                  onChange={(e) => setSelectedImageId(e.target.value)}
                  className="vestiq-input mb-3"
                >
                  {images.map((im) => (
                    <option key={im.id} value={im.id}>
                      {im.original_filename} ({im.skin_tone_manual || im.skin_tone_estimated || 'Analyzed'})
                    </option>
                  ))}
                </select>
                {activeImage && (
                  <div className="aspect-[3/4] max-h-60 overflow-hidden border border-sand bg-cream">
                    <AuthImage
                      src={activeImage.image_url}
                      alt="Selected Customer"
                      className="h-full w-full object-contain"
                    />
                  </div>
                )}
              </>
            )}
          </div>

          {/* 2. Garment & Size */}
          <div className="border border-sand bg-white p-5 space-y-4">
            <span className="block text-[11px] uppercase tracking-[0.18em] text-taupe">
              2. Outfit & Size Selection
            </span>
            <select
              value={selectedProductId}
              onChange={(e) => setSelectedProductId(e.target.value)}
              className="vestiq-input"
            >
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  [{p.category}] {p.name} (${p.price})
                </option>
              ))}
            </select>

            {activeProduct && (
              <div className="flex gap-3 border border-sand bg-ivory p-3">
                <img
                  src={activeProduct.image_url}
                  alt={activeProduct.name}
                  className="h-24 w-20 object-cover border border-sand bg-white"
                />
                <div className="text-xs space-y-1">
                  <p className="font-medium text-ink">{activeProduct.name}</p>
                  <p className="text-slate">
                    {activeProduct.color} • {activeProduct.fabric}
                  </p>
                  <p className="text-taupe">ID: {activeProduct.id}</p>
                  <p className="font-semibold text-ink">${activeProduct.price.toFixed(2)}</p>
                </div>
              </div>
            )}

            <div>
              <label className="block text-[11px] uppercase tracking-[0.16em] text-slate mb-2">
                Select Size (Calibrates Fit)
              </label>
              <div className="flex flex-wrap gap-2">
                {(activeProduct?.available_sizes || ['M']).map((sz) => (
                  <button
                    key={sz}
                    type="button"
                    onClick={() => setSelectedSize(sz)}
                    className={`px-3.5 py-1.5 text-xs border transition-colors ${
                      selectedSize === sz
                        ? 'border-charcoal bg-charcoal text-ivory'
                        : 'border-sand bg-white text-slate hover:border-charcoal/50'
                    }`}
                  >
                    {sz}
                  </button>
                ))}
              </div>
            </div>

            {/* 3. Engine, Pose & Scene */}
            <div className="border-t border-sand pt-4 space-y-3">
              <div>
                <label className="block text-[11px] uppercase tracking-[0.16em] text-slate mb-1.5">
                  Try-On Engine
                </label>
                <select
                  value={selectedProvider}
                  onChange={(e) => setSelectedProvider(e.target.value)}
                  className="vestiq-input"
                >
                  {availableProviders.map((pr) => (
                    <option key={pr.provider_name} value={pr.provider_name}>
                      {pr.display_name}
                    </option>
                  ))}
                </select>
              </div>

              {isPhotoRoom && (
                <div className="grid grid-cols-2 gap-2.5">
                  <div>
                    <label className="block text-[10px] uppercase tracking-[0.14em] text-slate mb-1">
                      Model Pose
                    </label>
                    <select
                      value={selectedPose}
                      onChange={(e) => setSelectedPose(e.target.value)}
                      className="vestiq-input text-xs py-2"
                    >
                      {POSES.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-[10px] uppercase tracking-[0.14em] text-slate mb-1">
                      Studio Scene
                    </label>
                    <select
                      value={selectedScene}
                      onChange={(e) => setSelectedScene(e.target.value)}
                      className="vestiq-input text-xs py-2"
                    >
                      {SCENES.map((s) => (
                        <option key={s.id} value={s.id}>
                          {s.label}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              )}
            </div>

            <button
              type="button"
              disabled={generating || !selectedImageId || !selectedProductId}
              onClick={() => runTryOn()}
              className="vestiq-btn-primary w-full"
            >
              <Wand2 className="h-4 w-4" />
              {generating ? 'Generating Try-On...' : 'Generate Try-On'}
            </button>
          </div>
        </div>

        {/* Output Viewer Column */}
        <div className="border border-sand bg-white p-6 lg:col-span-8 flex flex-col">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-sand pb-4">
            <div>
              <span className="text-[11px] uppercase tracking-[0.2em] text-gold">
                Output Preview
              </span>
              <h2 className="font-display text-2xl text-ink">
                {job ? `${job.product_name} (Size ${job.selected_size})` : 'Ready to Generate'}
              </h2>
            </div>

            {job && job.status === 'completed' && (
              <div className="flex border border-sand bg-ivory p-0.5 text-[11px]">
                {[
                  { id: 'comparison', label: 'Side-by-Side' },
                  { id: 'slider', label: 'Interactive Split' },
                  { id: 'result', label: 'Result Only' },
                ].map((m) => (
                  <button
                    key={m.id}
                    type="button"
                    onClick={() => setViewMode(m.id)}
                    className={`px-3 py-1.5 uppercase tracking-[0.12em] ${
                      viewMode === m.id ? 'bg-charcoal text-ivory' : 'text-slate'
                    }`}
                  >
                    {m.label}
                  </button>
                ))}
              </div>
            )}
          </div>

          {generating ? (
            <div className="flex flex-1 flex-col items-center justify-center py-24 text-center">
              <div className="h-10 w-10 animate-spin rounded-full border-2 border-sand border-t-charcoal" />
              <p className="mt-4 font-display text-2xl text-ink">
                {isPhotoRoom
                  ? 'Synthesizing Outfit with PhotoRoom Virtual Model...'
                  : 'Aligning Garment to Pose Geometry...'}
              </p>
              <p className="mt-1 text-xs text-slate">
                Applying Size {selectedSize} proportions & lighting harmonization.
              </p>
            </div>
          ) : job && job.status === 'completed' ? (
            <div className="mt-5 space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate bg-ivory border border-sand px-3.5 py-2">
                <span>
                  Status: <strong className="text-emerald-700 uppercase">{job.status}</strong> •
                  Job <code className="bg-white px-1">{job.id}</code>
                </span>
                <span>
                  Provider: <strong>{job.provider_name}</strong> ({job.inference_seconds}s)
                </span>
              </div>

              {viewMode === 'comparison' && (
                <div className="overflow-hidden border border-sand bg-cream">
                  <AuthImage
                    src={job.comparison_image_url}
                    alt="Original vs Generated Comparison"
                    className="mx-auto max-h-[600px] w-full object-contain"
                  />
                </div>
              )}

              {viewMode === 'result' && (
                <div className="overflow-hidden border border-sand bg-cream">
                  <AuthImage
                    src={job.result_image_url}
                    alt="Virtual Try-On Result"
                    className="mx-auto max-h-[600px] w-full object-contain"
                  />
                </div>
              )}

              {viewMode === 'slider' && activeImage && (
                <div className="space-y-3">
                  <div className="relative mx-auto aspect-[3/4] max-h-[580px] overflow-hidden border border-sand bg-cream">
                    <AuthImage
                      src={job.result_image_url}
                      alt="Generated"
                      className="h-full w-full object-contain"
                    />
                    <div
                      className="absolute inset-0 overflow-hidden"
                      style={{ clipPath: `inset(0 ${100 - sliderPos}% 0 0)` }}
                    >
                      <AuthImage
                        src={activeImage.image_url}
                        alt="Original"
                        className="h-full w-full object-contain"
                      />
                    </div>
                    <div
                      className="absolute inset-y-0 w-0.5 bg-gold shadow"
                      style={{ left: `${sliderPos}%` }}
                    />
                  </div>
                  <div className="flex items-center gap-3 text-xs text-slate">
                    <span>Original</span>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      value={sliderPos}
                      onChange={(e) => setSliderPos(Number(e.target.value))}
                      className="flex-1 accent-charcoal"
                    />
                    <span>Try-On</span>
                  </div>
                </div>
              )}

              <div className="flex flex-wrap gap-2.5">
                <button
                  type="button"
                  onClick={() =>
                    downloadProtectedFile(
                      `${job.result_image_url}?download=true`,
                      `vestiq_tryon_${job.id}.png`
                    )
                  }
                  className="vestiq-btn-primary px-4 py-2.5"
                >
                  <Download className="h-4 w-4" />
                  Download Result
                </button>
                <button
                  type="button"
                  onClick={() =>
                    downloadProtectedFile(
                      `/api/virtual-tryon/${job.id}/result?view=comparison&download=true`,
                      `vestiq_comparison_${job.id}.png`
                    )
                  }
                  className="vestiq-btn-secondary px-4 py-2.5"
                >
                  <Download className="h-4 w-4" />
                  Download Comparison
                </button>
                <button
                  type="button"
                  onClick={() => runTryOn()}
                  className="vestiq-btn-secondary px-4 py-2.5"
                >
                  <RefreshCw className="h-4 w-4" />
                  Regenerate
                </button>
                <button
                  type="button"
                  disabled={promoting}
                  onClick={handleUseResultAsBase}
                  className="vestiq-btn-secondary px-4 py-2.5"
                >
                  <Layers className="h-4 w-4" />
                  {promoting ? 'Updating...' : 'Layer / Change Next Outfit'}
                </button>
                <button
                  type="button"
                  onClick={handleSaveResult}
                  className="vestiq-btn-secondary px-4 py-2.5"
                >
                  {saved ? (
                    <Check className="h-4 w-4 text-emerald-700" />
                  ) : (
                    <Bookmark className="h-4 w-4" />
                  )}
                  {saved ? 'Saved' : 'Save Outfit'}
                </button>
              </div>

              {job.disclaimer && (
                <div className="border-l-2 border-gold bg-ivory p-3.5 text-xs leading-relaxed text-slate">
                  <strong className="text-ink">Model & Fit Transparency:</strong> {job.disclaimer}
                </div>
              )}
            </div>
          ) : (
            <div className="flex flex-1 flex-col items-center justify-center py-24 text-center">
              <Sparkles className="h-8 w-8 text-taupe" />
              <p className="mt-3 font-display text-2xl text-ink">
                Your Virtual Fitting Room Awaits
              </p>
              <p className="mt-1 max-w-md text-xs text-slate">
                Confirm your portrait, choose a garment and size on the left (or pick an outfit
                below), and click <strong>Generate Try-On</strong>.
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Quick Outfit Change Gallery */}
      <section className="border border-sand bg-white p-6">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-sand pb-4">
          <div>
            <p className="text-[11px] uppercase tracking-[0.2em] text-gold">Instant Outfit Change</p>
            <h3 className="font-display text-2xl text-ink">Switch Garment & Try Immediately</h3>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {categories.map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setOutfitCategoryFilter(cat)}
                className={`px-2.5 py-1 text-[11px] border ${
                  outfitCategoryFilter === cat
                    ? 'border-charcoal bg-charcoal text-ivory'
                    : 'border-sand bg-ivory text-slate'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>

        <div className="mt-4 flex gap-4 overflow-x-auto pb-2">
          {quickOutfits.map((p) => (
            <div
              key={p.id}
              onClick={() => {
                setSelectedProductId(p.id)
                const nextSz = p.available_sizes.includes(selectedSize)
                  ? selectedSize
                  : p.available_sizes[0] || 'M'
                setSelectedSize(nextSz)
              }}
              className={`w-40 flex-shrink-0 cursor-pointer border p-2 transition-colors ${
                selectedProductId === p.id
                  ? 'border-charcoal bg-cream/60'
                  : 'border-sand bg-ivory hover:border-charcoal/50'
              }`}
            >
              <img
                src={p.image_url}
                alt={p.name}
                className="aspect-[3/4] w-full object-cover bg-white"
              />
              <p className="mt-2 truncate text-xs font-medium text-ink">{p.name}</p>
              <p className="text-[10px] text-taupe">
                {p.color} • ${p.price}
              </p>
              <button
                type="button"
                disabled={generating || !selectedImageId}
                onClick={(e) => {
                  e.stopPropagation()
                  setSelectedProductId(p.id)
                  const nextSz = p.available_sizes.includes(selectedSize)
                    ? selectedSize
                    : p.available_sizes[0] || 'M'
                  setSelectedSize(nextSz)
                  runTryOn(p.id, nextSz)
                }}
                className="mt-2 w-full bg-charcoal py-1.5 text-[10px] uppercase tracking-[0.14em] text-ivory hover:bg-ink disabled:opacity-50"
              >
                Try Outfit
              </button>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}

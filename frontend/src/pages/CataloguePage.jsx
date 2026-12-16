import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Bookmark, Check, Search, Sparkles, Tag, Wand2 } from 'lucide-react'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'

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

export default function CataloguePage() {
  const [products, setProducts] = useState([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('All')
  const [occasion, setOccasion] = useState('All')
  const [availableOnly, setAvailableOnly] = useState(false)
  const [savedIds, setSavedIds] = useState(new Set())
  const [selectedProduct, setSelectedProduct] = useState(null)

  const { isAuthenticated } = useAuth()
  const navigate = useNavigate()

  const loadProducts = () => {
    setLoading(true)
    const params = new URLSearchParams()
    if (search.trim()) params.append('q', search.trim())
    if (category !== 'All') params.append('category', category)
    if (occasion !== 'All') params.append('occasion', occasion)
    if (availableOnly) params.append('available_only', 'true')
    api
      .get(`/api/products?${params.toString()}`)
      .then((res) => setProducts(res.data.items || []))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadProducts()
  }, [category, occasion, availableOnly])

  const handleSearchSubmit = (e) => {
    e.preventDefault()
    loadProducts()
  }

  const handleTryOn = (product) => {
    navigate(`/try-on?productId=${encodeURIComponent(product.id)}`)
  }

  const handleSave = async (product) => {
    if (!isAuthenticated) {
      navigate('/auth')
      return
    }
    try {
      await api.post('/api/users/saved-outfits', {
        product_id: product.id,
        selected_size: product.available_sizes?.[0] || 'M',
      })
      setSavedIds((prev) => new Set(prev).add(product.id))
    } catch {
      // ignore
    }
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
      <div className="flex flex-col justify-between gap-6 border-b border-sand pb-8 md:flex-row md:items-end">
        <div>
          <p className="text-[11px] uppercase tracking-[0.24em] text-gold">Atelier Inventory</p>
          <h1 className="mt-2 font-display text-4xl font-medium text-ink sm:text-5xl">
            Fashion Catalogue
          </h1>
          <p className="mt-2 text-sm text-slate">
            Curated garments across contemporary, formal, ethnic, and ceremonial collections.
            Automatically generated demonstration items are clearly marked as DEMO DATA.
          </p>
        </div>

        <form onSubmit={handleSearchSubmit} className="flex w-full max-w-md gap-2">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-3 h-4 w-4 text-taupe" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search silk, blazer, emerald, VQ-..."
              className="vestiq-input pl-9"
            />
          </div>
          <button type="submit" className="vestiq-btn-primary px-5">
            Search
          </button>
        </form>
      </div>

      {/* Filters */}
      <div className="mt-6 space-y-4">
        <div className="flex flex-wrap gap-2">
          {CATEGORIES.map((cat) => (
            <button
              key={cat}
              onClick={() => setCategory(cat)}
              className={`px-3.5 py-1.5 text-xs uppercase tracking-[0.14em] border transition-colors ${
                category === cat
                  ? 'border-charcoal bg-charcoal text-ivory'
                  : 'border-sand bg-white text-slate hover:border-charcoal/40'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-4 text-xs">
          <div className="flex items-center gap-3">
            <span className="uppercase tracking-[0.14em] text-taupe">Occasion:</span>
            <select
              value={occasion}
              onChange={(e) => setOccasion(e.target.value)}
              className="border border-sand bg-white px-3 py-1.5 text-xs text-ink focus:outline-none"
            >
              {['All', 'Casual', 'Formal', 'Office', 'Wedding', 'Party', 'Traditional', 'Ethnic', 'Festive'].map(
                (o) => (
                  <option key={o} value={o}>
                    {o}
                  </option>
                )
              )}
            </select>
            <label className="ml-2 flex items-center gap-2 text-slate cursor-pointer">
              <input
                type="checkbox"
                checked={availableOnly}
                onChange={(e) => setAvailableOnly(e.target.checked)}
                className="accent-charcoal"
              />
              In Stock Only
            </label>
          </div>
          <span className="text-taupe">{products.length} garments shown</span>
        </div>
      </div>

      {/* Grid */}
      {loading ? (
        <div className="mt-10 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {[...Array(8)].map((_, i) => (
            <div key={i} className="h-96 animate-pulse border border-sand bg-white" />
          ))}
        </div>
      ) : products.length === 0 ? (
        <div className="mt-12 border border-sand bg-white p-12 text-center text-sm text-slate">
          No garments match your active filters.
        </div>
      ) : (
        <div className="mt-8 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {products.map((p) => (
            <div key={p.id} className="vestiq-card flex flex-col overflow-hidden">
              <div
                className="relative aspect-[3/4] cursor-pointer overflow-hidden bg-cream"
                onClick={() => setSelectedProduct(p)}
              >
                <img
                  src={p.image_url}
                  alt={p.name}
                  className="h-full w-full object-cover transition-transform duration-500 hover:scale-105"
                />
                <div className="absolute left-3 top-3 flex flex-col gap-1">
                  {p.is_demo_data && (
                    <span className="bg-charcoal/90 px-2 py-0.5 text-[10px] uppercase tracking-[0.14em] text-ivory">
                      DEMO DATA
                    </span>
                  )}
                  {!p.is_available && (
                    <span className="bg-red-700 px-2 py-0.5 text-[10px] uppercase tracking-[0.14em] text-white">
                      Out of Stock
                    </span>
                  )}
                </div>
              </div>

              <div className="flex flex-1 flex-col p-4">
                <div className="flex items-center justify-between text-[10px] uppercase tracking-[0.16em] text-taupe">
                  <span>{p.category}</span>
                  <span>{p.id}</span>
                </div>
                <h3
                  onClick={() => setSelectedProduct(p)}
                  className="mt-1.5 cursor-pointer font-display text-xl leading-snug text-ink hover:underline"
                >
                  {p.name}
                </h3>
                <p className="mt-1 text-xs text-slate">
                  {p.color} • {p.fabric}
                </p>
                <div className="mt-2 flex flex-wrap gap-1">
                  {p.available_sizes.map((sz) => (
                    <span key={sz} className="border border-sand px-1.5 py-0.5 text-[10px] text-slate">
                      {sz}
                    </span>
                  ))}
                </div>

                <div className="mt-auto flex items-center justify-between border-t border-sand/60 pt-3 mt-4">
                  <span className="text-sm font-semibold text-ink">${p.price.toFixed(2)}</span>
                  <div className="flex items-center gap-1.5">
                    <button
                      onClick={() => handleSave(p)}
                      title="Save Outfit"
                      className="border border-sand p-2 text-slate hover:border-charcoal hover:text-ink"
                    >
                      {savedIds.has(p.id) ? (
                        <Check className="h-3.5 w-3.5 text-emerald-700" />
                      ) : (
                        <Bookmark className="h-3.5 w-3.5" />
                      )}
                    </button>
                    <button
                      disabled={!p.is_available}
                      onClick={() => handleTryOn(p)}
                      className="vestiq-btn-primary px-3 py-2 text-[10px]"
                    >
                      <Wand2 className="h-3 w-3" />
                      Try On
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Detail Modal */}
      {selectedProduct && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-ink/50 p-4 backdrop-blur-sm"
          onClick={() => setSelectedProduct(null)}
        >
          <div
            className="grid max-w-3xl grid-cols-1 overflow-hidden border border-sand bg-ivory md:grid-cols-2"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="aspect-[3/4] bg-cream">
              <img
                src={selectedProduct.image_url}
                alt={selectedProduct.name}
                className="h-full w-full object-cover"
              />
            </div>
            <div className="flex flex-col p-6">
              <div className="flex items-center justify-between text-[11px] uppercase tracking-[0.16em] text-taupe">
                <span>
                  {selectedProduct.category} / {selectedProduct.subcategory}
                </span>
                <span>{selectedProduct.id}</span>
              </div>
              <h2 className="mt-2 font-display text-3xl text-ink">{selectedProduct.name}</h2>
              <p className="mt-2 text-lg font-medium text-ink">${selectedProduct.price.toFixed(2)}</p>
              <p className="mt-4 text-xs leading-relaxed text-slate">{selectedProduct.description}</p>
              <div className="mt-4 space-y-1.5 border-t border-sand pt-4 text-xs text-slate">
                <p>
                  <strong className="text-ink">Colour:</strong> {selectedProduct.color}
                </p>
                <p>
                  <strong className="text-ink">Fabric:</strong> {selectedProduct.fabric}
                </p>
                <p>
                  <strong className="text-ink">Style:</strong> {selectedProduct.style}
                </p>
                <p>
                  <strong className="text-ink">Occasions:</strong> {selectedProduct.occasion}
                </p>
                <p>
                  <strong className="text-ink">Sizes:</strong>{' '}
                  {selectedProduct.available_sizes.join(', ')}
                </p>
              </div>
              <div className="mt-auto flex gap-3 pt-6">
                <button
                  disabled={!selectedProduct.is_available}
                  onClick={() => handleTryOn(selectedProduct)}
                  className="vestiq-btn-primary flex-1"
                >
                  <Wand2 className="h-4 w-4" />
                  Launch Virtual Try-On
                </button>
                <button
                  onClick={() => setSelectedProduct(null)}
                  className="vestiq-btn-secondary"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

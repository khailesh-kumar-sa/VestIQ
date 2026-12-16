import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Download,
  Edit3,
  Image as ImageIcon,
  Plus,
  Search,
  Shield,
  Trash2,
  Upload,
} from 'lucide-react'
import api, { downloadProtectedFile } from '../api/client'
import { useAuth } from '../context/AuthContext'

const EMPTY_FORM = {
  id: '',
  name: '',
  description: '',
  category: 'Shirts',
  subcategory: 'Tailored Shirt',
  color: 'Ivory',
  fabric: 'Cotton Poplin',
  style: 'Modern Minimalist',
  occasion: 'Office, Formal',
  available_sizes: 'XS,S,M,L,XL',
  price: '95.00',
  is_available: true,
  garment_type: 'upper_body',
}

export default function AdminPage() {
  const { isAuthenticated, isAdmin } = useAuth()
  const [tab, setTab] = useState('products') // 'products' | 'sessions' | 'tryons'

  const [overview, setOverview] = useState(null)
  const [products, setProducts] = useState([])
  const [sessions, setSessions] = useState([])
  const [tryons, setTryons] = useState([])
  const [search, setSearch] = useState('')
  const [catFilter, setCatFilter] = useState('All')

  // Product modal
  const [modalOpen, setModalOpen] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [statusMsg, setStatusMsg] = useState('')
  const [errorMsg, setErrorMsg] = useState('')

  const loadAll = async () => {
    try {
      const [ov, pr, se, tr] = await Promise.all([
        api.get('/api/admin/overview'),
        api.get('/api/products'),
        api.get('/api/admin/sessions'),
        api.get('/api/admin/tryon-jobs'),
      ])
      setOverview(ov.data)
      setProducts(pr.data.items || [])
      setSessions(se.data || [])
      setTryons(tr.data || [])
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Failed to load admin telemetry.')
    }
  }

  useEffect(() => {
    if (isAuthenticated && isAdmin) {
      loadAll()
    }
  }, [isAuthenticated, isAdmin])

  if (!isAuthenticated || !isAdmin) {
    return (
      <div className="mx-auto max-w-xl px-4 py-20 text-center">
        <div className="border border-sand bg-white p-10">
          <Shield className="mx-auto h-8 w-8 text-gold" />
          <h1 className="mt-4 font-display text-3xl text-ink">Admin Authorization Required</h1>
          <p className="mt-2 text-sm text-slate">
            Please sign in using the administrator account (<code>admin@vestiq.demo</code>) to
            manage products, CSV imports, and platform analytics.
          </p>
          <Link to="/auth" className="vestiq-btn-primary mt-6">
            Sign In as Admin
          </Link>
        </div>
      </div>
    )
  }

  const openCreate = () => {
    setEditingId(null)
    setForm(EMPTY_FORM)
    setModalOpen(true)
  }

  const openEdit = (p) => {
    setEditingId(p.id)
    setForm({
      id: p.id,
      name: p.name,
      description: p.description,
      category: p.category,
      subcategory: p.subcategory,
      color: p.color,
      fabric: p.fabric,
      style: p.style,
      occasion: p.occasion,
      available_sizes: (p.available_sizes || []).join(','),
      price: String(p.price),
      is_available: p.is_available,
      garment_type: p.garment_type || 'upper_body',
    })
    setModalOpen(true)
  }

  const handleSaveProduct = async (e) => {
    e.preventDefault()
    setErrorMsg('')
    setStatusMsg('')
    const sizes = form.available_sizes
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)

    const payload = {
      name: form.name,
      description: form.description,
      category: form.category,
      subcategory: form.subcategory,
      color: form.color,
      fabric: form.fabric,
      style: form.style,
      occasion: form.occasion,
      available_sizes: sizes.length ? sizes : ['M'],
      price: Number(form.price),
      is_available: Boolean(form.is_available),
      garment_type: form.garment_type,
    }

    try {
      if (editingId) {
        await api.put(`/api/admin/products/${editingId}`, payload)
        setStatusMsg(`Updated product ${editingId}.`)
      } else {
        if (form.id.trim()) payload.id = form.id.trim()
        await api.post('/api/admin/products', payload)
        setStatusMsg('Created new catalogue product.')
      }
      setModalOpen(false)
      loadAll()
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Failed to save product.')
    }
  }

  const handleToggleAvailability = async (p) => {
    await api.put(`/api/admin/products/${p.id}`, { is_available: !p.is_available })
    loadAll()
  }

  const handleDeleteProduct = async (pid) => {
    await api.delete(`/api/admin/products/${pid}`)
    setStatusMsg(`Deleted product ${pid}.`)
    loadAll()
  }

  const handleProductImageUpload = async (pid, file) => {
    if (!file) return
    const fd = new FormData()
    fd.append('file', file)
    try {
      await api.post(`/api/admin/products/${pid}/image`, fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setStatusMsg(`Updated image for ${pid}.`)
      loadAll()
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Image upload failed.')
    }
  }

  const handleCsvImport = async (file) => {
    if (!file) return
    const fd = new FormData()
    fd.append('file', file)
    try {
      const res = await api.post('/api/admin/products/import', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setStatusMsg(
        `CSV Import complete: ${res.data.created} created, ${res.data.updated} updated.`
      )
      loadAll()
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'CSV import failed.')
    }
  }

  const filteredProducts = products.filter((p) => {
    const matchesCat = catFilter === 'All' || p.category === catFilter
    const q = search.trim().toLowerCase()
    const matchesQ =
      !q ||
      p.id.toLowerCase().includes(q) ||
      p.name.toLowerCase().includes(q) ||
      p.color.toLowerCase().includes(q) ||
      p.occasion.toLowerCase().includes(q)
    return matchesCat && matchesQ
  })

  const categories = ['All', ...Array.from(new Set(products.map((p) => p.category)))]

  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8 space-y-8">
      <div className="flex flex-col justify-between gap-4 border-b border-sand pb-6 md:flex-row md:items-end">
        <div>
          <p className="text-[11px] uppercase tracking-[0.24em] text-gold">Studio Administration</p>
          <h1 className="mt-2 font-display text-4xl text-ink sm:text-5xl">Admin Dashboard</h1>
          <p className="mt-1 text-xs text-slate">
            Manage catalogue items, inventory availability, CSV import/export, and AI engine telemetry.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <label className="vestiq-btn-secondary cursor-pointer py-2 px-4">
            <Upload className="h-3.5 w-3.5" />
            Import CSV
            <input
              type="file"
              accept=".csv"
              className="hidden"
              onChange={(e) => handleCsvImport(e.target.files?.[0])}
            />
          </label>
          <button
            type="button"
            onClick={() =>
              downloadProtectedFile('/api/admin/products/export', 'vestiq_catalogue_export.csv')
            }
            className="vestiq-btn-secondary py-2 px-4"
          >
            <Download className="h-3.5 w-3.5" />
            Export CSV
          </button>
          <button type="button" onClick={openCreate} className="vestiq-btn-primary py-2 px-4">
            <Plus className="h-3.5 w-3.5" />
            Add Product
          </button>
        </div>
      </div>

      {statusMsg && (
        <div className="border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs text-emerald-800">
          {statusMsg}
        </div>
      )}
      {errorMsg && (
        <div className="border border-red-200 bg-red-50 px-4 py-2.5 text-xs text-red-700">
          {errorMsg}
        </div>
      )}

      {/* Overview Metrics */}
      {overview && (
        <div className="grid grid-cols-2 gap-4 md:grid-cols-5">
          {[
            { label: 'Total Products', value: overview.metrics.total_products },
            { label: 'In Stock', value: overview.metrics.available_products },
            { label: 'Registered Users', value: overview.metrics.total_users },
            { label: 'AI Rec Sessions', value: overview.metrics.total_recommendation_sessions },
            { label: 'Try-On Jobs', value: overview.metrics.completed_tryon_jobs },
          ].map((m) => (
            <div key={m.label} className="border border-sand bg-white p-4">
              <p className="text-[10px] uppercase tracking-[0.16em] text-taupe">{m.label}</p>
              <p className="mt-1 font-display text-3xl text-ink">{m.value}</p>
            </div>
          ))}
        </div>
      )}

      {/* Tabs */}
      <div className="flex gap-2 border-b border-sand">
        {[
          { id: 'products', label: `Catalogue (${products.length})` },
          { id: 'sessions', label: `Recommendation Sessions (${sessions.length})` },
          { id: 'tryons', label: `Virtual Try-On Jobs (${tryons.length})` },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`px-4 py-2.5 text-xs uppercase tracking-[0.14em] border-b-2 transition-colors ${
              tab === t.id
                ? 'border-charcoal text-ink font-semibold'
                : 'border-transparent text-slate hover:text-ink'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'products' && (
        <div className="space-y-4">
          <div className="flex flex-wrap gap-3">
            <div className="relative flex-1 min-w-[240px]">
              <Search className="absolute left-3 top-3 h-4 w-4 text-taupe" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Filter by ID, name, color, occasion..."
                className="vestiq-input pl-9"
              />
            </div>
            <select
              value={catFilter}
              onChange={(e) => setCatFilter(e.target.value)}
              className="vestiq-input w-48"
            >
              {categories.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>

          <div className="overflow-x-auto border border-sand bg-white">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-sand bg-ivory text-[10px] uppercase tracking-[0.16em] text-taupe">
                <tr>
                  <th className="p-3">Product</th>
                  <th className="p-3">Category</th>
                  <th className="p-3">Color / Fabric</th>
                  <th className="p-3">Sizes</th>
                  <th className="p-3">Price</th>
                  <th className="p-3">Status</th>
                  <th className="p-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand/60">
                {filteredProducts.map((p) => (
                  <tr key={p.id} className="hover:bg-ivory/60">
                    <td className="p-3">
                      <div className="flex items-center gap-3">
                        <img
                          src={`${p.image_url}?t=${encodeURIComponent(p.created_at)}`}
                          alt={p.name}
                          className="h-12 w-9 object-cover border border-sand bg-cream"
                        />
                        <div>
                          <p className="font-medium text-ink">{p.name}</p>
                          <p className="text-[10px] text-taupe">
                            {p.id} {p.is_demo_data ? '• DEMO DATA' : ''}
                          </p>
                        </div>
                      </div>
                    </td>
                    <td className="p-3 text-slate">{p.category}</td>
                    <td className="p-3 text-slate">
                      {p.color} / {p.fabric}
                    </td>
                    <td className="p-3 text-slate">{p.available_sizes.join(', ')}</td>
                    <td className="p-3 font-medium text-ink">${p.price.toFixed(2)}</td>
                    <td className="p-3">
                      <button
                        onClick={() => handleToggleAvailability(p)}
                        className={`px-2.5 py-1 text-[10px] uppercase tracking-[0.12em] border ${
                          p.is_available
                            ? 'border-emerald-300 bg-emerald-50 text-emerald-800'
                            : 'border-red-300 bg-red-50 text-red-700'
                        }`}
                      >
                        {p.is_available ? 'In Stock' : 'Out of Stock'}
                      </button>
                    </td>
                    <td className="p-3 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <label
                          title="Upload Custom Product Image"
                          className="cursor-pointer border border-sand p-1.5 text-slate hover:border-charcoal hover:text-ink"
                        >
                          <ImageIcon className="h-3.5 w-3.5" />
                          <input
                            type="file"
                            accept=".jpg,.jpeg,.png,.webp"
                            className="hidden"
                            onChange={(e) => handleProductImageUpload(p.id, e.target.files?.[0])}
                          />
                        </label>
                        <button
                          onClick={() => openEdit(p)}
                          title="Edit"
                          className="border border-sand p-1.5 text-slate hover:border-charcoal hover:text-ink"
                        >
                          <Edit3 className="h-3.5 w-3.5" />
                        </button>
                        <button
                          onClick={() => handleDeleteProduct(p.id)}
                          title="Delete"
                          className="border border-red-200 p-1.5 text-red-700 hover:bg-red-50"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'sessions' && (
        <div className="overflow-x-auto border border-sand bg-white">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-sand bg-ivory text-[10px] uppercase tracking-[0.16em] text-taupe">
              <tr>
                <th className="p-3">Session ID</th>
                <th className="p-3">Customer</th>
                <th className="p-3">Occasion / Theme</th>
                <th className="p-3">Category / Size</th>
                <th className="p-3">Results</th>
                <th className="p-3">Created</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sand/60">
              {sessions.map((s) => (
                <tr key={s.id}>
                  <td className="p-3 font-mono text-[11px]">{s.id}</td>
                  <td className="p-3">{s.user_email}</td>
                  <td className="p-3">
                    {s.occasion} {s.theme ? `(${s.theme})` : ''}
                  </td>
                  <td className="p-3">
                    {s.preferred_category || 'All'} / {s.preferred_size || 'Any'}
                  </td>
                  <td className="p-3">{s.results_count}</td>
                  <td className="p-3 text-taupe">{new Date(s.created_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'tryons' && (
        <div className="overflow-x-auto border border-sand bg-white">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-sand bg-ivory text-[10px] uppercase tracking-[0.16em] text-taupe">
              <tr>
                <th className="p-3">Job ID</th>
                <th className="p-3">Customer</th>
                <th className="p-3">Product</th>
                <th className="p-3">Size</th>
                <th className="p-3">Provider</th>
                <th className="p-3">Status</th>
                <th className="p-3">Time</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sand/60">
              {tryons.map((j) => (
                <tr key={j.id}>
                  <td className="p-3 font-mono text-[11px]">{j.id}</td>
                  <td className="p-3">{j.user_email}</td>
                  <td className="p-3">{j.product_name || j.product_id}</td>
                  <td className="p-3">{j.selected_size}</td>
                  <td className="p-3">{j.provider_name}</td>
                  <td className="p-3 uppercase font-medium">{j.status}</td>
                  <td className="p-3">{j.inference_seconds ? `${j.inference_seconds}s` : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Add / Edit Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/50 p-4 backdrop-blur-sm">
          <form
            onSubmit={handleSaveProduct}
            className="max-h-[90vh] w-full max-w-2xl overflow-y-auto border border-sand bg-ivory p-6 space-y-4"
          >
            <h2 className="font-display text-3xl text-ink">
              {editingId ? `Edit ${editingId}` : 'Add Catalogue Product'}
            </h2>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {!editingId && (
                <div>
                  <label className="block text-[11px] uppercase tracking-[0.14em] text-slate mb-1">
                    Product ID (Optional)
                  </label>
                  <input
                    value={form.id}
                    onChange={(e) => setForm({ ...form, id: e.target.value })}
                    placeholder="Auto-generated if empty"
                    className="vestiq-input"
                  />
                </div>
              )}
              <div>
                <label className="block text-[11px] uppercase tracking-[0.14em] text-slate mb-1">
                  Product Name
                </label>
                <input
                  required
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  className="vestiq-input"
                />
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-[0.14em] text-slate mb-1">
                  Category
                </label>
                <input
                  required
                  value={form.category}
                  onChange={(e) => setForm({ ...form, category: e.target.value })}
                  className="vestiq-input"
                />
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-[0.14em] text-slate mb-1">
                  Subcategory
                </label>
                <input
                  required
                  value={form.subcategory}
                  onChange={(e) => setForm({ ...form, subcategory: e.target.value })}
                  className="vestiq-input"
                />
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-[0.14em] text-slate mb-1">
                  Colour
                </label>
                <input
                  required
                  value={form.color}
                  onChange={(e) => setForm({ ...form, color: e.target.value })}
                  className="vestiq-input"
                />
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-[0.14em] text-slate mb-1">
                  Fabric
                </label>
                <input
                  required
                  value={form.fabric}
                  onChange={(e) => setForm({ ...form, fabric: e.target.value })}
                  className="vestiq-input"
                />
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-[0.14em] text-slate mb-1">
                  Style
                </label>
                <input
                  required
                  value={form.style}
                  onChange={(e) => setForm({ ...form, style: e.target.value })}
                  className="vestiq-input"
                />
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-[0.14em] text-slate mb-1">
                  Occasion
                </label>
                <input
                  required
                  value={form.occasion}
                  onChange={(e) => setForm({ ...form, occasion: e.target.value })}
                  className="vestiq-input"
                />
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-[0.14em] text-slate mb-1">
                  Available Sizes (comma separated)
                </label>
                <input
                  required
                  value={form.available_sizes}
                  onChange={(e) => setForm({ ...form, available_sizes: e.target.value })}
                  className="vestiq-input"
                />
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-[0.14em] text-slate mb-1">
                  Price ($)
                </label>
                <input
                  required
                  type="number"
                  step="0.01"
                  value={form.price}
                  onChange={(e) => setForm({ ...form, price: e.target.value })}
                  className="vestiq-input"
                />
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-[0.14em] text-slate mb-1">
                  Garment Type (VTON Region)
                </label>
                <select
                  value={form.garment_type}
                  onChange={(e) => setForm({ ...form, garment_type: e.target.value })}
                  className="vestiq-input"
                >
                  <option value="upper_body">upper_body</option>
                  <option value="lower_body">lower_body</option>
                  <option value="full_body">full_body</option>
                </select>
              </div>
              <div className="flex items-center pt-5">
                <label className="flex items-center gap-2 text-xs text-ink cursor-pointer">
                  <input
                    type="checkbox"
                    checked={form.is_available}
                    onChange={(e) => setForm({ ...form, is_available: e.target.checked })}
                    className="accent-charcoal"
                  />
                  Available / In Stock
                </label>
              </div>
            </div>
            <div>
              <label className="block text-[11px] uppercase tracking-[0.14em] text-slate mb-1">
                Description
              </label>
              <textarea
                required
                rows={3}
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                className="vestiq-input"
              />
            </div>
            <div className="flex justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="vestiq-btn-secondary"
              >
                Cancel
              </button>
              <button type="submit" className="vestiq-btn-primary">
                Save Product
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}

import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Camera, Cpu, Layers, ShieldCheck, Sparkles, Wand2 } from 'lucide-react'
import api from '../api/client'

export default function LandingPage() {
  const [featured, setFeatured] = useState([])
  const [capabilities, setCapabilities] = useState(null)

  useEffect(() => {
    api
      .get('/api/products?available_only=true')
      .then((res) => setFeatured((res.data.items || []).slice(0, 4)))
      .catch(() => {})
    api
      .get('/api/system/capabilities')
      .then((res) => setCapabilities(res.data))
      .catch(() => {})
  }, [])

  return (
    <div className="bg-ivory">
      {/* Hero */}
      <section className="relative overflow-hidden border-b border-sand">
        <div className="mx-auto grid max-w-7xl grid-cols-1 items-center gap-12 px-4 py-20 sm:px-6 lg:grid-cols-12 lg:px-8 lg:py-28">
          <div className="lg:col-span-7">
            <div className="mb-6 inline-flex items-center gap-2 border border-sand bg-white px-3.5 py-1.5 text-[11px] uppercase tracking-[0.22em] text-slate">
              <Sparkles className="h-3.5 w-3.5 text-gold" />
              Bespoke AI Fashion Atelier • Research Prototype
            </div>
            <h1 className="font-display text-5xl font-medium leading-[1.06] tracking-tight text-ink sm:text-6xl lg:text-7xl">
              VESTIQ
              <span className="block text-3xl italic font-normal text-slate sm:text-4xl mt-2">
                Intelligence Meets Style.
              </span>
            </h1>
            <p className="mt-6 max-w-2xl text-base leading-relaxed text-slate sm:text-lg">
              An end-to-end fashion intelligence studio. Upload your photograph with explicit consent,
              receive computer-vision visual analysis, discover occasion-tailored garments from our
              curated atelier catalogue, and preview outfits directly via local virtual try-on.
            </p>
            <div className="mt-9 flex flex-wrap items-center gap-4">
              <Link to="/studio" className="vestiq-btn-primary">
                Get Started
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link to="/catalogue" className="vestiq-btn-secondary">
                Explore Catalogue
              </Link>
            </div>
            <div className="mt-10 grid grid-cols-3 gap-6 border-t border-sand pt-8 max-w-lg">
              <div>
                <p className="font-display text-3xl text-ink">36+</p>
                <p className="mt-1 text-[11px] uppercase tracking-[0.16em] text-taupe">
                  Demo Garments
                </p>
              </div>
              <div>
                <p className="font-display text-3xl text-ink">100%</p>
                <p className="mt-1 text-[11px] uppercase tracking-[0.16em] text-taupe">
                  Local Open-Source AI
                </p>
              </div>
              <div>
                <p className="font-display text-3xl text-ink">0</p>
                <p className="mt-1 text-[11px] uppercase tracking-[0.16em] text-taupe">
                  Paid APIs Used
                </p>
              </div>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="grid grid-cols-2 gap-4">
              {featured.length > 0 ? (
                featured.map((item, idx) => (
                  <Link
                    key={item.id}
                    to="/catalogue"
                    className={`vestiq-card overflow-hidden p-3 ${idx % 2 === 1 ? 'mt-6' : ''}`}
                  >
                    <div className="aspect-[3/4] overflow-hidden bg-cream">
                      <img
                        src={item.image_url}
                        alt={item.name}
                        className="h-full w-full object-cover transition-transform duration-500 hover:scale-105"
                      />
                    </div>
                    <div className="mt-3">
                      <span className="text-[10px] uppercase tracking-[0.18em] text-taupe">
                        {item.category}
                      </span>
                      <p className="truncate text-xs font-medium text-ink mt-0.5">{item.name}</p>
                    </div>
                  </Link>
                ))
              ) : (
                <div className="col-span-2 border border-sand bg-white p-10 text-center text-sm text-slate">
                  Curating atelier showcase...
                </div>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* How VESTIQ Works */}
      <section className="border-b border-sand bg-white py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="max-w-2xl">
            <p className="text-[11px] uppercase tracking-[0.24em] text-gold">The Workflow</p>
            <h2 className="mt-2 font-display text-4xl font-medium text-ink">
              How VESTIQ Works
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-slate">
              Four deliberate stages connect computer vision, multimodal style matching, and local
              virtual try-on inside a privacy-first workspace.
            </p>
          </div>

          <div className="mt-12 grid grid-cols-1 gap-6 md:grid-cols-4">
            {[
              {
                step: '01',
                icon: Camera,
                title: 'Consent & Upload',
                body: 'Upload your portrait with explicit consent. Photographs stay private to your authenticated session and can be deleted anytime.',
              },
              {
                step: '02',
                icon: Cpu,
                title: 'Visual Analysis',
                body: 'MediaPipe Pose and OpenCV CIE L*a*b* colorimetry extract framing, lighting, and objective skin-tone category with manual override.',
              },
              {
                step: '03',
                icon: Layers,
                title: 'AI Recommendation',
                body: 'Hybrid scoring pairs occasion rules, color harmony, and Fashion-CLIP visual embeddings strictly against active SQLite inventory.',
              },
              {
                step: '04',
                icon: Wand2,
                title: 'Virtual Try-On',
                body: 'Visualize selected garments aligned to your pose geometry and size, compare before & after, and download or save to your wardrobe.',
              },
            ].map((card) => (
              <div key={card.step} className="border border-sand bg-ivory p-6">
                <div className="flex items-center justify-between">
                  <span className="font-display text-2xl text-taupe">{card.step}</span>
                  <card.icon className="h-5 w-5 text-charcoal" />
                </div>
                <h3 className="mt-5 font-display text-2xl text-ink">{card.title}</h3>
                <p className="mt-2 text-xs leading-relaxed text-slate">{card.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* AI Recommendation & VTON Explanations */}
      <section className="py-20">
        <div className="mx-auto grid max-w-7xl grid-cols-1 gap-8 px-4 sm:px-6 lg:grid-cols-2 lg:px-8">
          <div className="border border-sand bg-white p-8">
            <p className="text-[11px] uppercase tracking-[0.22em] text-gold">Hybrid Engine</p>
            <h3 className="mt-2 font-display text-3xl text-ink">
              Explainable AI Recommendations
            </h3>
            <p className="mt-3 text-sm leading-relaxed text-slate">
              Every recommendation is grounded in live database availability, size fit, budget
              bounds, occasion-theme semantics, perceptual color harmony, and Fashion-CLIP
              (<code className="text-xs bg-cream px-1.5 py-0.5">patrickjohncyh/fashion-clip</code>,
              MIT License) visual embeddings. Each item includes a transparent score breakdown and
              natural-language rationale.
            </p>
          </div>

          <div className="border border-sand bg-white p-8">
            <div className="flex items-center justify-between">
              <p className="text-[11px] uppercase tracking-[0.22em] text-gold">Interchangeable VTON</p>
              <ShieldCheck className="h-4 w-4 text-slate" />
            </div>
            <h3 className="mt-2 font-display text-3xl text-ink">
              Transparent Virtual Try-On Architecture
            </h3>
            <p className="mt-3 text-sm leading-relaxed text-slate">
              VESTIQ implements an interchangeable try-on provider interface. On CPU-only hosts,
              it executes real local MediaPipe Pose + Selfie Segmentation + OpenCV mesh warping
              and clearly labels previews as pose-guided warping (not diffusion synthesis). When an
              8 GB+ CUDA GPU is present, the Apache-2.0 FASHN VTON v1.5 diffusion adapter activates.
            </p>
            {capabilities?.vton && (
              <div className="mt-4 border-t border-sand pt-4 text-xs text-slate">
                Active Host Provider:{' '}
                <span className="font-semibold text-ink">{capabilities.vton.active_provider}</span>{' '}
                • CUDA GPU:{' '}
                <span className="font-semibold text-ink">
                  {capabilities.vton.cuda_available ? capabilities.vton.gpu_name : 'Not present (CPU Mode)'}
                </span>
              </div>
            )}
          </div>
        </div>
      </section>
    </div>
  )
}

import React, { useEffect, useState } from 'react'
import { fetchProtectedImageUrl } from '../api/client'

export default function AuthImage({ src, alt, className = '' }) {
  const [blobUrl, setBlobUrl] = useState(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    if (!src) return
    let active = true
    let createdUrl = null
    setFailed(false)

    // Public product images load directly; private customer/tryon images fetch with Bearer token
    if (src.startsWith('/api/products/')) {
      setBlobUrl(src)
      return
    }

    fetchProtectedImageUrl(src)
      .then((url) => {
        createdUrl = url
        if (active) setBlobUrl(url)
      })
      .catch(() => {
        if (active) setFailed(true)
      })

    return () => {
      active = false
      if (createdUrl) URL.revokeObjectURL(createdUrl)
    }
  }, [src])

  if (failed) {
    return (
      <div className={`flex items-center justify-center bg-cream text-xs text-slate ${className}`}>
        Protected image unavailable
      </div>
    )
  }

  if (!blobUrl) {
    return <div className={`animate-pulse bg-cream ${className}`} />
  }

  return <img src={blobUrl} alt={alt} className={className} />
}

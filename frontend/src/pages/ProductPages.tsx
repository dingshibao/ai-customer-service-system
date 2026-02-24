import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { businessApi, Merchant, Product } from '../api/business'
import './ProductPages.css'

export function MerchantList() {
  const [list, setList] = useState<Merchant[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    businessApi
      .listMerchants(1)
      .then((data) => {
        if (!cancelled) setList(data)
      })
      .catch((e) => {
        if (!cancelled) setError(e.message || '加载失败')
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  if (loading) return <div className="page-loading">加载中…</div>
  if (error) return <div className="page-error">{error}</div>

  return (
    <div className="product-pages">
      <h1 className="page-title">商家列表</h1>
      <p className="page-desc">选择商家查看产品，并可联系该商家智能客服</p>
      <div className="merchant-grid">
        {list.map((m) => (
          <Link key={m.id} to={`/products/merchant/${m.id}`} className="merchant-card">
            <div className="merchant-card-header">
              <span className="merchant-card-name">{m.name}</span>
              {m.short_name && <span className="merchant-card-short">{m.short_name}</span>}
            </div>
            {m.contact_phone && (
              <div className="merchant-card-meta">📞 {m.contact_phone}</div>
            )}
            <div className="merchant-card-action">查看产品 · 联系客服 →</div>
          </Link>
        ))}
      </div>
      {list.length === 0 && <div className="page-empty">暂无商家</div>}
    </div>
  )
}

export function MerchantDetail() {
  const { merchantId } = useParams<{ merchantId: string }>()
  const id = merchantId ? parseInt(merchantId, 10) : NaN
  const [merchant, setMerchant] = useState<Merchant | null>(null)
  const [products, setProducts] = useState<Product[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!id || Number.isNaN(id)) {
      setLoading(false)
      setError('无效的商家 ID')
      return
    }
    let cancelled = false
    Promise.all([businessApi.getMerchant(id), businessApi.listMerchantProducts(id)])
      .then(([m, p]) => {
        if (!cancelled) {
          setMerchant(m)
          setProducts(p)
        }
      })
      .catch((e) => {
        if (!cancelled) setError(e.message || '加载失败')
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [id])

  if (loading) return <div className="page-loading">加载中…</div>
  if (error || !merchant) return <div className="page-error">{error || '商家不存在'}</div>

  return (
    <div className="product-pages">
      <div className="page-header-row">
        <Link to="/products" className="page-back">← 返回商家列表</Link>
      </div>
      <h1 className="page-title">{merchant.name}</h1>
      {(merchant.contact_phone || merchant.contact_email) && (
        <div className="merchant-detail-meta">
          {merchant.contact_phone && <span>📞 {merchant.contact_phone}</span>}
          {merchant.contact_email && <span>✉️ {merchant.contact_email}</span>}
        </div>
      )}
      <div className="merchant-detail-actions">
        <Link to={`/chat?merchantId=${merchant.id}&merchantName=${encodeURIComponent(merchant.name)}`} className="btn btn-primary">
          联系智能客服
        </Link>
      </div>
      <h2 className="section-title">在售产品</h2>
      <div className="product-grid">
        {products.map((p) => (
          <div key={p.id} className="product-card">
            <div className="product-card-name">{p.name}</div>
            <div className="product-card-sku">{p.sku}</div>
            <div className="product-card-price">¥ {p.price.toFixed(2)}</div>
            {p.stock !== undefined && <div className="product-card-stock">库存 {p.stock} {p.unit || '件'}</div>}
          </div>
        ))}
      </div>
      {products.length === 0 && <div className="page-empty">该商家暂无产品</div>}
    </div>
  )
}

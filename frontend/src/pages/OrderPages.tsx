import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  businessApi,
  Order,
  OrderWithItems,
  Shipment,
  ShipmentWithTracks,
} from '../api/business'
import { useUser } from '../context/UserContext'
import './OrderPages.css'

const STATUS_MAP: Record<string, string> = {
  completed: '已完成',
  shipped: '已发货',
  transit: '运输中',
  delivered: '已签收',
}

export function OrderList() {
  const { currentUser } = useUser()
  const [list, setList] = useState<Order[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!currentUser) {
      setList([])
      setLoading(false)
      return
    }
    let cancelled = false
    businessApi
      .listOrdersByUserId(currentUser.id)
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
  }, [currentUser?.id])

  if (!currentUser) return <div className="page-empty">请先在右上角选择用户</div>
  if (loading) return <div className="page-loading">加载中…</div>
  if (error) return <div className="page-error">{error}</div>

  return (
    <div className="order-pages">
      <h1 className="page-title">我的订单</h1>
      <p className="page-desc">当前用户：{currentUser.nickname || `用户 ${currentUser.id}`}</p>
      <div className="order-list">
        {list.map((o) => (
          <Link key={o.id} to={`/orders/${o.id}`} className="order-card">
            <div className="order-card-row">
              <span className="order-card-no">{o.order_no}</span>
              <span className={`order-card-status order-card-status--${o.status}`}>
                {STATUS_MAP[o.status] ?? o.status}
              </span>
            </div>
            <div className="order-card-row">
              <span>¥ {o.total_amount.toFixed(2)}</span>
              {o.created_at && <span className="order-card-time">{o.created_at.slice(0, 10)}</span>}
            </div>
          </Link>
        ))}
      </div>
      {list.length === 0 && <div className="page-empty">暂无订单</div>}
    </div>
  )
}

export function OrderDetail() {
  const { orderId } = useParams<{ orderId: string }>()
  const id = orderId ? parseInt(orderId, 10) : NaN
  const [order, setOrder] = useState<OrderWithItems | null>(null)
  const [shipments, setShipments] = useState<Shipment[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!id || Number.isNaN(id)) {
      setLoading(false)
      setError('无效的订单 ID')
      return
    }
    let cancelled = false
    Promise.all([businessApi.getOrderWithItemsById(id), businessApi.listShipmentsByOrderId(id)])
      .then(([o, s]) => {
        if (!cancelled) {
          setOrder(o)
          setShipments(s)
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
  if (error || !order) return <div className="page-error">{error || '订单不存在'}</div>

  return (
    <div className="order-pages">
      <div className="page-header-row">
        <Link to="/orders" className="page-back">← 返回订单列表</Link>
      </div>
      <h1 className="page-title">订单 {order.order_no}</h1>
      <div className="order-detail-meta">
        <span className={`order-card-status order-card-status--${order.status}`}>
          {STATUS_MAP[order.status] ?? order.status}
        </span>
        <span>¥ {order.total_amount.toFixed(2)}</span>
        {order.receiver_name && <span>收件人 {order.receiver_name}</span>}
      </div>

      <h2 className="section-title">商品明细</h2>
      <div className="order-items-table">
        {order.items.map((item) => (
          <div key={item.id} className="order-item-row">
            <span className="order-item-name">{item.product_name}</span>
            <span>{item.sku}</span>
            <span>×{item.quantity}</span>
            <span>¥ {item.amount.toFixed(2)}</span>
          </div>
        ))}
      </div>

      <h2 className="section-title">物流信息</h2>
      <div className="shipment-list">
        {shipments.map((s) => (
          <Link key={s.id} to={`/orders/${order.id}/shipment/${s.id}`} className="shipment-card">
            <div className="shipment-card-row">
              <span className="shipment-card-no">{s.shipment_no}</span>
              <span className={`order-card-status order-card-status--${s.status}`}>
                {STATUS_MAP[s.status] ?? s.status}
              </span>
            </div>
            <div className="shipment-card-carrier">{s.carrier_name || s.carrier}</div>
            {s.shipped_at && <div className="shipment-card-time">发货时间：{s.shipped_at}</div>}
            <div className="shipment-card-action">查看轨迹 →</div>
          </Link>
        ))}
      </div>
      {shipments.length === 0 && <div className="page-empty">暂无物流信息</div>}
    </div>
  )
}

export function ShipmentDetail() {
  const { orderId, shipmentId } = useParams<{ orderId: string; shipmentId: string }>()
  const sid = shipmentId ? parseInt(shipmentId, 10) : NaN
  const [shipment, setShipment] = useState<ShipmentWithTracks | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!sid || Number.isNaN(sid)) {
      setLoading(false)
      setError('无效的物流单 ID')
      return
    }
    let cancelled = false
    businessApi
      .getShipmentWithTracksById(sid)
      .then((data) => {
        if (!cancelled) setShipment(data)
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
  }, [sid])

  if (loading) return <div className="page-loading">加载中…</div>
  if (error || !shipment) return <div className="page-error">{error || '物流单不存在'}</div>

  return (
    <div className="order-pages">
      <div className="page-header-row">
        <Link to={orderId ? `/orders/${orderId}` : '/orders'} className="page-back">
          ← 返回订单详情
        </Link>
      </div>
      <h1 className="page-title">物流轨迹</h1>
      <div className="shipment-detail-meta">
        <span>运单号：{shipment.shipment_no}</span>
        <span>{shipment.carrier_name || shipment.carrier}</span>
        <span className={`order-card-status order-card-status--${shipment.status}`}>
          {STATUS_MAP[shipment.status] ?? shipment.status}
        </span>
      </div>
      <div className="track-timeline">
        {shipment.tracks.map((t, i) => (
          <div key={t.id} className="track-item">
            <div className="track-dot" />
            {i < shipment.tracks.length - 1 && <div className="track-line" />}
            <div className="track-content">
              <div className="track-desc">{t.status_desc}</div>
              {t.location && <div className="track-location">{t.location}</div>}
              {t.occurred_at && <div className="track-time">{t.occurred_at}</div>}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

const API_BASE = '/api'

export interface Merchant {
  id: number
  name: string
  short_name?: string
  contact_phone?: string
  contact_email?: string
  status: number
  created_at?: string
  updated_at?: string
}

export interface Product {
  id: number
  merchant_id: number
  sku: string
  name: string
  category?: string
  price: number
  stock: number
  unit?: string
  description?: string
  status: number
  created_at?: string
  updated_at?: string
}

export interface User {
  id: number
  open_id: string
  phone?: string
  nickname?: string
  created_at?: string
  updated_at?: string
}

export interface OrderItem {
  id: number
  order_id: number
  product_id: number
  sku: string
  product_name: string
  quantity: number
  price: number
  amount: number
  created_at?: string
}

export interface Order {
  id: number
  order_no: string
  merchant_id: number
  user_id: string
  total_amount: number
  status: string
  pay_time?: string
  receiver_name?: string
  receiver_phone?: string
  receiver_addr?: string
  remark?: string
  created_at?: string
  updated_at?: string
}

export interface OrderWithItems extends Order {
  items: OrderItem[]
}

export interface ShipmentTrack {
  id: number
  shipment_id: number
  status_desc: string
  location?: string
  occurred_at?: string
  created_at?: string
}

export interface Shipment {
  id: number
  order_id: number
  shipment_no: string
  carrier: string
  carrier_name?: string
  status: string
  shipped_at?: string
  delivered_at?: string
  receiver_addr?: string
  created_at?: string
  updated_at?: string
}

export interface ShipmentWithTracks extends Shipment {
  tracks: ShipmentTrack[]
}

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`)
  if (!res.ok) throw new Error(res.statusText)
  const json = await res.json()
  return json.data !== undefined ? json.data : json
}

export const businessApi = {
  listMerchants: (status?: number) => get<Merchant[]>(`/merchants${status != null ? `?status=${status}` : ''}`),
  getMerchant: (id: number) => get<Merchant>(`/merchants/${id}`),
  listMerchantProducts: (merchantId: number, params?: { category?: string; status?: number }) => {
    const q = new URLSearchParams()
    if (params?.category) q.set('category', params.category)
    if (params?.status != null) q.set('status', String(params.status))
    const query = q.toString()
    return get<Product[]>(`/merchants/${merchantId}/products${query ? `?${query}` : ''}`)
  },
  listProducts: (params?: { merchant_id?: number; category?: string; status?: number }) => {
    const q = new URLSearchParams()
    if (params?.merchant_id != null) q.set('merchant_id', String(params.merchant_id))
    if (params?.category) q.set('category', params.category)
    if (params?.status != null) q.set('status', String(params.status))
    const query = q.toString()
    return get<Product[]>(`/products${query ? `?${query}` : ''}`)
  },
  getProduct: (id: number) => get<Product>(`/products/${id}`),
  listUsers: (limit = 100) => get<User[]>(`/users?limit=${limit}`),
  getUserById: (id: number) => get<User>(`/users/by-id/${id}`),
  getUserByOpenId: (openId: string) => get<User>(`/users/by-openid/${encodeURIComponent(openId)}`),
  listOrders: (params?: { user_id?: string; merchant_id?: number; status?: string; limit?: number }) => {
    const q = new URLSearchParams()
    if (params?.user_id) q.set('user_id', params.user_id)
    if (params?.merchant_id != null) q.set('merchant_id', String(params.merchant_id))
    if (params?.status) q.set('status', params.status)
    if (params?.limit != null) q.set('limit', String(params.limit))
    const query = q.toString()
    return get<Order[]>(`/orders${query ? `?${query}` : ''}`)
  },
  listOrdersByUserId: (userId: number, params?: { status?: string; limit?: number }) => {
    const q = new URLSearchParams()
    if (params?.status) q.set('status', params.status)
    if (params?.limit != null) q.set('limit', String(params.limit))
    const query = q.toString()
    return get<Order[]>(`/users/by-id/${userId}/orders${query ? `?${query}` : ''}`)
  },
  getOrderWithItemsById: (orderId: number) => get<OrderWithItems>(`/orders/by-id/${orderId}`),
  getOrderWithItemsByNo: (orderNo: string) => get<OrderWithItems>(`/orders/by-no/${encodeURIComponent(orderNo)}`),
  listShipmentsByOrderId: (orderId: number) => get<Shipment[]>(`/orders/${orderId}/shipments`),
  getShipmentWithTracksById: (shipmentId: number) => get<ShipmentWithTracks>(`/shipments/by-id/${shipmentId}`),
  getShipmentWithTracksByNo: (shipmentNo: string) =>
    get<ShipmentWithTracks>(`/shipments/by-no/${encodeURIComponent(shipmentNo)}`),
}

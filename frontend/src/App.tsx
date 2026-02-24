import { type ReactNode } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { UserProvider } from './context/UserContext'
import { ChatSessionProvider } from './context/ChatSessionContext'
import { Layout } from './components/Layout'
import { MerchantList, MerchantDetail } from './pages/ProductPages'
import { OrderList, OrderDetail, ShipmentDetail } from './pages/OrderPages'
import { ChatSessionList, ChatRoom } from './pages/ChatPages'
import { useUser } from './context/UserContext'
import './App.css'

function ChatSessionProviderWithUser({ children }: { children: ReactNode }) {
  const { currentUser } = useUser()
  return <ChatSessionProvider userId={currentUser?.id ?? null}>{children}</ChatSessionProvider>
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<Layout />}>
        <Route index element={<Navigate to="/products" replace />} />
        <Route path="products" element={<MerchantList />} />
        <Route path="products/merchant/:merchantId" element={<MerchantDetail />} />
        <Route path="orders" element={<OrderList />} />
        <Route path="orders/:orderId" element={<OrderDetail />} />
        <Route path="orders/:orderId/shipment/:shipmentId" element={<ShipmentDetail />} />
        <Route path="chat" element={<ChatSessionList />} />
        <Route path="chat/:sessionId" element={<ChatRoom />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

function App() {
  return (
    <div className="app">
      <UserProvider>
        <ChatSessionProviderWithUser>
          <BrowserRouter>
            <AppRoutes />
          </BrowserRouter>
        </ChatSessionProviderWithUser>
      </UserProvider>
    </div>
  )
}

export default App

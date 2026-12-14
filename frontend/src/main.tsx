import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { createBrowserRouter, Navigate, RouterProvider } from 'react-router'

import { AppLayout } from './components/AppLayout'
import './index.css'
import { AccountsPage } from './pages/AccountsPage'
import { AuditPage } from './pages/AuditPage'
import { CrashPage, NotFoundPage } from './pages/FallbackPages'
import { HistoryPage } from './pages/HistoryPage'
import { LoginPage } from './pages/LoginPage'
import { RiskPage } from './pages/RiskPage'
import { ScorePage } from './pages/ScorePage'
import { TransferPage } from './pages/TransferPage'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: false, staleTime: 30_000 },
    mutations: { retry: false },
  },
})

const router = createBrowserRouter([
  { path: '/', element: <Navigate to="/conturi" replace /> },
  { path: '/login', element: <LoginPage />, errorElement: <CrashPage /> },
  {
    element: <AppLayout />,
    errorElement: <CrashPage />,
    children: [
      { path: '/conturi', element: <AccountsPage /> },
      { path: '/conturi/:accountId/istoric', element: <HistoryPage /> },
      { path: '/transfer', element: <TransferPage /> },
      { path: '/risc', element: <RiskPage /> },
      { path: '/scor', element: <ScorePage /> },
      { path: '/audit', element: <AuditPage /> },
    ],
  },
  { path: '*', element: <NotFoundPage /> },
])

createRoot(document.getElementById('root') as HTMLElement).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </StrictMode>,
)

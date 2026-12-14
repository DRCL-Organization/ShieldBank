import { useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { Link, Navigate, NavLink, Outlet, useLocation, useNavigate } from 'react-router'

import { hasSession, logout, onSessionEnd } from '../api/client'
import { useMe } from '../api/queries'
import { RateLimitBanner } from './RateLimitBanner'
import { ShieldMark } from './ShieldMark'

const NAV_ITEMS = [
  { to: '/conturi', label: 'Conturi', short: 'Conturi' },
  { to: '/carduri', label: 'Carduri', short: 'Carduri' },
  { to: '/transfer', label: 'Transfer', short: 'Transfer' },
  { to: '/risc', label: 'Risc', short: 'Risc' },
  { to: '/credit', label: 'Credit', short: 'Credit' },
]
const STAFF_NAV_ITEM = { to: '/audit', label: 'Audit', short: 'Audit' }

export function AppLayout() {
  const location = useLocation()
  if (!hasSession()) {
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />
  }
  return <SignedInLayout />
}

function SignedInLayout() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const me = useMe()

  useEffect(
    () =>
      onSessionEnd(() => {
        queryClient.clear()
        navigate('/login', { replace: true, state: { expired: true } })
      }),
    [navigate, queryClient],
  )

  async function signOut() {
    await logout()
    queryClient.clear()
    navigate('/login', { replace: true })
  }

  const fullName = me.data ? `${me.data.first_name} ${me.data.last_name}` : ''
  const navItems = me.data?.is_staff ? [...NAV_ITEMS, STAFF_NAV_ITEM] : NAV_ITEMS

  return (
    <div className="min-h-dvh pb-[calc(4rem+env(safe-area-inset-bottom))] md:pb-0">
      <header className="border-b border-line bg-surface">
        <div className="mx-auto flex h-16 max-w-page items-center gap-10 px-4 md:px-6">
          <Link to="/conturi" className="flex items-center gap-2 text-title font-semibold">
            <ShieldMark className="size-5" />
            ShieldBank
          </Link>
          <nav aria-label="Principal" className="hidden h-full gap-8 md:flex">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `flex items-center border-b-2 pt-0.5 transition-colors duration-200 ${
                    isActive
                      ? 'border-primary text-primary'
                      : 'border-transparent text-muted hover:text-primary'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-6">
            <span className="hidden text-label text-muted md:inline">{fullName}</span>
            <button
              type="button"
              onClick={signOut}
              className="h-11 text-label font-semibold underline-offset-4 hover:underline"
            >
              Ieșire
            </button>
          </div>
        </div>
      </header>

      <RateLimitBanner />

      <main className="mx-auto max-w-page px-4 py-6 md:px-6 md:py-10">
        <Outlet />
      </main>

      <nav
        aria-label="Principal"
        className="fixed inset-x-0 bottom-0 z-10 grid auto-cols-fr grid-flow-col border-t border-line bg-surface pb-[env(safe-area-inset-bottom)] md:hidden"
      >
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              `flex h-16 items-center justify-center border-t-2 text-label font-semibold ${
                isActive ? 'border-primary text-primary' : 'border-transparent text-muted'
              }`
            }
          >
            {item.short}
          </NavLink>
        ))}
      </nav>
    </div>
  )
}

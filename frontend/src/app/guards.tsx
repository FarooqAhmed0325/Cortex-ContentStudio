import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { Spinner } from '../components/ui'
import Dashboard from '../pages/Dashboard'
import type { Role } from '../types'
import { useAuth } from './AuthContext'

function FullPageSpinner() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50">
      <Spinner className="h-8 w-8" />
    </div>
  )
}

/** Signed-in users only. */
export function RequireAuth() {
  const { user, initializing } = useAuth()
  const location = useLocation()
  if (initializing) return <FullPageSpinner />
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return <Outlet />
}

/** Signed-out users only (login and register pages). */
export function GuestOnly() {
  const { user, initializing } = useAuth()
  if (initializing) return <FullPageSpinner />
  if (user) return <Navigate to="/" replace />
  return <Outlet />
}

/** Sends users without the right role back to the dashboard. The API enforces this too. */
export function RequireRole({ roles }: { roles: Role[] }) {
  const { user } = useAuth()
  if (!user || !roles.includes(user.role)) return <Navigate to="/" replace />
  return <Outlet />
}

/** The home page: the usual dashboard for organization users, the admin overview for platform admins. */
export function HomeRoute() {
  const { user } = useAuth()
  if (user?.role === 'platform_admin') return <Navigate to="/admin" replace />
  return <Dashboard />
}

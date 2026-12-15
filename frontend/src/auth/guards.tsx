import { Navigate, Outlet, useLocation } from 'react-router'
import { useCurrentUser } from './hooks'

/*
 * Route guards decide which page to show. They are for convenience, not security:
 * the backend makes the same checks (CurrentUser / ReadyUser in app/api/deps.py).
 */

/** Pages for anyone logged in, even with a temporary password. */
export function RequireLogin() {
  const { data: user } = useCurrentUser()
  const location = useLocation()
  // Remember where they were heading, so LoginPage can send them back there.
  if (!user) return <Navigate to="/login" replace state={{ from: location }} />
  return <Outlet />
}

/** Pages for users who have chosen their own password. Nest inside RequireLogin. */
export function RequireOwnPassword() {
  const { data: user } = useCurrentUser()
  if (user?.must_change_password) return <Navigate to="/change-password" replace />
  return <Outlet />
}

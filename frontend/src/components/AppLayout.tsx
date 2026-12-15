import { Link, Outlet } from 'react-router'
import { getErrorMessage } from '../api/client'
import { useCurrentUser, useLogout } from '../auth/hooks'
import { ErrorMessage } from './ErrorMessage'

/** Header shown on every normal page. The page itself renders in <Outlet />. */
export function AppLayout() {
  const { data: user } = useCurrentUser()
  const logout = useLogout()
  return (
    <>
      <header className="border-b border-slate-800">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
          <Link to="/" className="mr-auto text-lg font-bold">
            Game Reviews
          </Link>
          <span className="text-sm text-slate-400">{user?.username}</span>
          <Link to="/change-password" className="text-sm text-slate-300 hover:text-white">
            Change password
          </Link>
          <button
            type="button"
            onClick={() => logout.mutate()}
            disabled={logout.isPending}
            className="cursor-pointer text-sm text-slate-300 hover:text-white disabled:opacity-60"
          >
            Log out
          </button>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-8">
        {logout.isError && <ErrorMessage>{getErrorMessage(logout.error)}</ErrorMessage>}
        <Outlet />
      </main>
    </>
  )
}

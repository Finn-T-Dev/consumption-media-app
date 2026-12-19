import { Link, Outlet } from 'react-router'
import { getErrorMessage } from '../api/client'
import { useCurrentUser, useLogout } from '../auth/hooks'
import { ErrorMessage } from './ErrorMessage'
import { ScrollToTop } from './ScrollToTop'

/** Header shown on every normal page. The page itself renders in <Outlet />. */
export function AppLayout() {
  const { data: user } = useCurrentUser()
  const logout = useLogout()
  return (
    <>
      <ScrollToTop />
      <header className="border-b border-slate-800">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
          <Link to="/" className="mr-auto text-lg font-bold">
            Media Reviews
          </Link>
          <Link to="/" className="text-sm text-slate-300 hover:text-white">
            Games
          </Link>
          <Link to="/movies" className="text-sm text-slate-300 hover:text-white">
            Movies
          </Link>
          <Link to="/my-reviews" className="text-sm text-slate-300 hover:text-white">
            My reviews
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
      {/* RAWG's terms ask for a link, and TMDB's for this exact sentence. */}
      <footer className="mx-auto max-w-5xl px-4 pb-8 text-sm text-slate-400">
        Game data from{' '}
        <a href="https://rawg.io" target="_blank" rel="noreferrer" className="underline">
          RAWG
        </a>
        . Movie data from{' '}
        <a
          href="https://www.themoviedb.org"
          target="_blank"
          rel="noreferrer"
          className="underline"
        >
          TMDB
        </a>
        . This product uses the TMDB API but is not endorsed or certified by TMDB.
      </footer>
    </>
  )
}

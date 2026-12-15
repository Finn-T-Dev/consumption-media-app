import { Route, Routes } from 'react-router'
import { getErrorMessage } from './api/client'
import { RequireLogin, RequireOwnPassword } from './auth/guards'
import { useCurrentUser } from './auth/hooks'
import { AppLayout } from './components/AppLayout'
import { Button } from './components/Button'
import { CenteredCard } from './components/CenteredCard'
import { ErrorMessage } from './components/ErrorMessage'
import { ChangePasswordPage } from './pages/ChangePasswordPage'
import { GamePage } from './pages/GamePage'
import { LoginPage } from './pages/LoginPage'
import { MyReviewsPage } from './pages/MyReviewsPage'
import { NotFoundPage } from './pages/NotFoundPage'
import { SearchPage } from './pages/SearchPage'

function App() {
  const session = useCurrentUser()

  // Wait until we know who is logged in, so the login page doesn't flash up on every refresh.
  if (session.isPending) {
    return (
      <p role="status" className="p-8 text-center text-slate-400">
        Loading…
      </p>
    )
  }
  // Only when we have no answer at all; a failed background refresh keeps the last one.
  if (session.data === undefined) {
    return (
      <CenteredCard title="Game Reviews">
        <div className="space-y-4">
          <ErrorMessage>{getErrorMessage(session.error)}</ErrorMessage>
          <Button onClick={() => void session.refetch()} disabled={session.isFetching}>
            Try again
          </Button>
        </div>
      </CenteredCard>
    )
  }

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<RequireLogin />}>
        <Route path="/change-password" element={<ChangePasswordPage />} />
        <Route element={<RequireOwnPassword />}>
          <Route element={<AppLayout />}>
            <Route index element={<SearchPage />} />
            <Route path="/games/:gameId" element={<GamePage />} />
            <Route path="/my-reviews" element={<MyReviewsPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Route>
      </Route>
    </Routes>
  )
}

export default App

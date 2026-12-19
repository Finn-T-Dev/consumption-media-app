import type { SubmitEvent } from 'react'
import { Navigate, useLocation, type Location } from 'react-router'
import { getErrorMessage } from '../api/client'
import { useCurrentUser, useLogin } from '../auth/hooks'
import { Button } from '../components/Button'
import { CenteredCard } from '../components/CenteredCard'
import { ErrorMessage } from '../components/ErrorMessage'
import { TextField } from '../components/TextField'

export function LoginPage() {
  const { data: user } = useCurrentUser()
  const login = useLogin()
  const location = useLocation()

  // Covers both a login that just succeeded and visiting /login while logged in.
  if (user) {
    const state = location.state as { from?: Location } | null
    return <Navigate to={state?.from ?? '/'} replace />
  }

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    login.mutate({
      username: String(form.get('username')).trim(),
      password: String(form.get('password')),
    })
  }

  return (
    <CenteredCard title="Media Reviews">
      <form onSubmit={handleSubmit} className="space-y-4">
        <TextField
          label="Username"
          name="username"
          autoComplete="username"
          autoCapitalize="none"
          spellCheck={false}
          required
          autoFocus
        />
        <TextField
          label="Password"
          name="password"
          type="password"
          autoComplete="current-password"
          required
        />
        {login.isError && <ErrorMessage>{getErrorMessage(login.error)}</ErrorMessage>}
        <Button type="submit" disabled={login.isPending} className="w-full">
          {login.isPending ? 'Logging in…' : 'Log in'}
        </Button>
      </form>
    </CenteredCard>
  )
}

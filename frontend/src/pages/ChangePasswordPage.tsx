import { useState, type SubmitEvent } from 'react'
import { Link, useNavigate } from 'react-router'
import { getErrorMessage } from '../api/client'
import { useChangePassword, useCurrentUser, useLogout } from '../auth/hooks'
import { Button } from '../components/Button'
import { CenteredCard } from '../components/CenteredCard'
import { ErrorMessage } from '../components/ErrorMessage'
import { TextField } from '../components/TextField'

// Keep in step with backend/app/schemas/auth.py, which has the final say.
const MIN_PASSWORD_LENGTH = 12
const MAX_PASSWORD_LENGTH = 128

function findProblem(newPassword: string, confirmation: string): string | null {
  if (newPassword.length < MIN_PASSWORD_LENGTH) {
    return `Your new password needs at least ${MIN_PASSWORD_LENGTH} characters.`
  }
  if (newPassword.length > MAX_PASSWORD_LENGTH) {
    return `Your new password can be at most ${MAX_PASSWORD_LENGTH} characters.`
  }
  if (newPassword !== confirmation) return "The new passwords don't match."
  return null
}

export function ChangePasswordPage() {
  const { data: user } = useCurrentUser()
  const changePassword = useChangePassword()
  const logout = useLogout()
  const navigate = useNavigate()
  const [problem, setProblem] = useState<string | null>(null)

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const newPassword = String(form.get('new-password'))
    const foundProblem = findProblem(newPassword, String(form.get('confirm-password')))
    setProblem(foundProblem)
    changePassword.reset() // clear any error from the previous attempt
    if (foundProblem) return
    changePassword.mutate(
      { current_password: String(form.get('current-password')), new_password: newPassword },
      { onSuccess: () => navigate('/', { replace: true }) },
    )
  }

  const isForced = user?.must_change_password ?? false
  const failure = changePassword.error ?? logout.error
  const errorMessage = problem ?? (failure ? getErrorMessage(failure) : null)

  return (
    <CenteredCard title={isForced ? 'Choose your password' : 'Change password'}>
      {isForced && (
        <p className="mb-4 text-sm text-slate-300">
          You logged in with a temporary password. Choose your own to continue.
        </p>
      )}
      <form onSubmit={handleSubmit} className="space-y-4">
        {/* Hidden, but tells password managers which account to update. */}
        <input type="text" autoComplete="username" value={user?.username ?? ''} readOnly hidden />
        <TextField
          label={isForced ? 'Temporary password' : 'Current password'}
          name="current-password"
          type="password"
          autoComplete="current-password"
          required
        />
        <TextField
          label="New password"
          name="new-password"
          type="password"
          autoComplete="new-password"
          hint={`At least ${MIN_PASSWORD_LENGTH} characters.`}
          required
        />
        <TextField
          label="Confirm new password"
          name="confirm-password"
          type="password"
          autoComplete="new-password"
          required
        />
        {errorMessage && <ErrorMessage>{errorMessage}</ErrorMessage>}
        <Button type="submit" disabled={changePassword.isPending} className="w-full">
          {changePassword.isPending ? 'Saving…' : 'Save password'}
        </Button>
      </form>
      <div className="mt-4 text-center text-sm text-slate-400">
        {isForced ? (
          <button
            type="button"
            onClick={() => logout.mutate()}
            className="cursor-pointer hover:text-white"
          >
            Log out
          </button>
        ) : (
          <Link to="/" className="hover:text-white">
            Cancel
          </Link>
        )}
      </div>
    </CenteredCard>
  )
}

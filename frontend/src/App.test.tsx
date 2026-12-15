import { QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { describe, expect, it } from 'vitest'
import App from './App'
import { createQueryClient } from './auth/session'
import { alice, installFakeBackend } from './test/fakeBackend'

const NEW_PASSWORD = 'a brand new passphrase'

function renderApp(path = '/') {
  render(
    <QueryClientProvider client={createQueryClient()}>
      <MemoryRouter initialEntries={[path]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  return userEvent.setup()
}

type TestUser = ReturnType<typeof userEvent.setup>

async function logIn(user: TestUser, password = 'correct password') {
  await user.type(await screen.findByLabelText('Username'), 'alice')
  await user.type(screen.getByLabelText('Password'), password)
  await user.click(screen.getByRole('button', { name: 'Log in' }))
}

async function fillInNewPassword(
  user: TestUser,
  input: { current?: string; next?: string; confirm?: string } = {},
) {
  const { current = 'correct password', next = NEW_PASSWORD, confirm = next } = input
  await user.type(await screen.findByLabelText(/^(Current|Temporary) password$/), current)
  await user.type(screen.getByLabelText('New password'), next)
  await user.type(screen.getByLabelText('Confirm new password'), confirm)
  await user.click(screen.getByRole('button', { name: 'Save password' }))
}

const findHome = () => screen.findByRole('heading', { name: 'Welcome, alice' })

describe('logging in and out', () => {
  it('asks for a login, then shows the home page', async () => {
    installFakeBackend()
    const user = renderApp()
    await logIn(user)
    expect(await findHome()).toBeInTheDocument()
  })

  it('shows an error for a wrong password and stays on the login page', async () => {
    installFakeBackend()
    const user = renderApp()
    await logIn(user, 'wrong')
    expect(await screen.findByRole('alert')).toHaveTextContent('Incorrect username or password.')
    expect(screen.getByLabelText('Username')).toHaveValue('alice')
  })

  it('returns to the page that was asked for', async () => {
    installFakeBackend()
    const user = renderApp('/change-password')
    await logIn(user)
    expect(await screen.findByRole('heading', { name: 'Change password' })).toBeInTheDocument()
  })

  it('skips the login page when already logged in', async () => {
    installFakeBackend({ loggedIn: true })
    renderApp('/login')
    expect(await findHome()).toBeInTheDocument()
  })

  it('logs out', async () => {
    installFakeBackend({ loggedIn: true })
    const user = renderApp()
    await user.click(await screen.findByRole('button', { name: 'Log out' }))
    expect(await screen.findByLabelText('Username')).toBeInTheDocument()
  })
})

describe('changing password', () => {
  it('makes users with a temporary password choose their own', async () => {
    installFakeBackend({ account: { ...alice, must_change_password: true } })
    const user = renderApp()
    await logIn(user)
    expect(await screen.findByRole('heading', { name: 'Choose your password' })).toBeInTheDocument()
    await fillInNewPassword(user)
    expect(await findHome()).toBeInTheDocument()
  })

  it.each([
    [{ next: 'short' }, /at least 12 characters/],
    [{ confirm: 'something different' }, /don't match/],
    [{ current: 'wrong' }, /current password is incorrect/],
  ])('explains the problem with %o', async (input, message) => {
    const backend = installFakeBackend({ loggedIn: true })
    const user = renderApp('/change-password')
    await fillInNewPassword(user, input)
    expect(await screen.findByRole('alert')).toHaveTextContent(message)
    expect(backend.password).toBe('correct password')
  })

  it('returns to login if the session has ended', async () => {
    const backend = installFakeBackend({ loggedIn: true })
    const user = renderApp('/change-password')
    await screen.findByLabelText('New password')
    backend.sessionUser = null
    await fillInNewPassword(user)
    expect(await screen.findByLabelText('Username')).toBeInTheDocument()
  })
})

it('shows a not-found page for unknown addresses', async () => {
  installFakeBackend({ loggedIn: true })
  renderApp('/nope')
  expect(await screen.findByRole('heading', { name: 'Page not found' })).toBeInTheDocument()
})

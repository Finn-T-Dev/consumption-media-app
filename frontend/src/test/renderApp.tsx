import { QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import App from '../App'
import { createQueryClient } from '../auth/session'

export type TestUser = ReturnType<typeof userEvent.setup>

/** Opens the whole app at an address, and returns a pretend person to click and type. */
export function renderApp(path = '/'): TestUser {
  render(
    <QueryClientProvider client={createQueryClient()}>
      <MemoryRouter initialEntries={[path]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  return userEvent.setup()
}

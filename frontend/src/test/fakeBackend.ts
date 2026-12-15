import { vi } from 'vitest'
import type { User } from '../api/auth'

export const alice: User = {
  id: 1,
  username: 'alice',
  email: 'alice@example.com',
  is_admin: false,
  must_change_password: false,
}

function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status })
}

function error(status: number, code: string, message: string): Response {
  return json(status, { detail: { code, message } })
}

/**
 * Replaces fetch() with a tiny in-memory version of the auth endpoints, so tests exercise
 * our real API client. Change `sessionUser` mid-test to simulate e.g. an expired session.
 */
export function installFakeBackend(options: { account?: User; loggedIn?: boolean } = {}) {
  const account = options.account ?? alice
  const backend = {
    password: 'correct password',
    sessionUser: options.loggedIn ? account : null,
  }

  const fakeFetch = async (url: string, init?: RequestInit): Promise<Response> => {
    const body: Record<string, string> =
      typeof init?.body === 'string' ? JSON.parse(init.body) : {}

    switch (`${init?.method} ${url}`) {
      case 'POST /api/v1/auth/login':
        if (body.username !== account.username || body.password !== backend.password) {
          return error(401, 'invalid_credentials', 'Incorrect username or password.')
        }
        backend.sessionUser = account
        return json(200, backend.sessionUser)
      case 'POST /api/v1/auth/logout':
        backend.sessionUser = null
        return new Response(null, { status: 204 })
      case 'GET /api/v1/auth/me':
        if (!backend.sessionUser) return error(401, 'not_authenticated', 'Please log in.')
        return json(200, backend.sessionUser)
      case 'POST /api/v1/auth/change-password':
        if (!backend.sessionUser) return error(401, 'not_authenticated', 'Please log in.')
        if (body.current_password !== backend.password) {
          return error(400, 'incorrect_password', 'Your current password is incorrect.')
        }
        backend.password = body.new_password
        backend.sessionUser = { ...backend.sessionUser, must_change_password: false }
        return json(200, backend.sessionUser)
      default:
        throw new Error(`Unexpected request: ${init?.method} ${url}`)
    }
  }
  vi.stubGlobal('fetch', vi.fn(fakeFetch))
  return backend
}

/** Any failed API call. `code` is for our code to branch on; `message` is safe to show. */
export class ApiError extends Error {
  /** HTTP status, or 0 if no response arrived at all. */
  readonly status: number
  readonly code: string

  constructor(status: number, code: string, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
}

/**
 * The one place that calls fetch(). Every other file in src/api builds on this.
 * T must match the backend's response schema: it is a promise to TypeScript, not a runtime check.
 */
export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  let response: Response
  try {
    response = await fetch(`/api/v1${path}`, {
      method: options.method ?? 'GET',
      headers: options.body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      // Send the session cookie (this is the default, stated because login relies on it).
      credentials: 'same-origin',
    })
  } catch {
    throw new ApiError(0, 'network_error', "Can't reach the server. Check your connection.")
  }

  if (response.status === 204) return undefined as T

  // Not every reply is JSON: a crashed server or proxy may send HTML or nothing.
  const data: unknown = await response.json().catch(() => undefined)
  if (!response.ok) throw toApiError(response.status, data)
  if (data === undefined) {
    throw new ApiError(response.status, 'invalid_response', 'The server sent an unexpected reply.')
  }
  return data as T
}

function toApiError(status: number, data: unknown): ApiError {
  // Errors we raise ourselves: {"detail": {"code": "...", "message": "..."}}
  if (isRecord(data) && isRecord(data.detail)) {
    const { code, message } = data.detail
    if (typeof code === 'string' && typeof message === 'string') {
      return new ApiError(status, code, message)
    }
  }
  // FastAPI's built-in validation errors, written for developers rather than users.
  if (status === 422) {
    return new ApiError(status, 'validation_error', 'Please check the details you entered.')
  }
  return new ApiError(status, 'unexpected_error', 'Something went wrong. Please try again.')
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

export function getErrorMessage(error: unknown): string {
  return error instanceof ApiError ? error.message : 'Something went wrong. Please try again.'
}

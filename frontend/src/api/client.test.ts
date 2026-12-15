import { describe, expect, it, vi } from 'vitest'
import { request } from './client'

function respondWith(response: Response) {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response))
}

describe('request', () => {
  it('passes on our own error code and message', async () => {
    const detail = { code: 'some_code', message: 'Some message.' }
    respondWith(new Response(JSON.stringify({ detail }), { status: 403 }))
    await expect(request('/x')).rejects.toMatchObject({ status: 403, ...detail })
  })

  it('handles FastAPI validation errors', async () => {
    respondWith(new Response(JSON.stringify({ detail: [{ msg: 'too short' }] }), { status: 422 }))
    await expect(request('/x')).rejects.toMatchObject({ code: 'validation_error' })
  })

  it('handles replies that are not JSON', async () => {
    respondWith(new Response('<h1>Bad gateway</h1>', { status: 502 }))
    await expect(request('/x')).rejects.toMatchObject({ status: 502, code: 'unexpected_error' })
    respondWith(new Response('<h1>Hello</h1>', { status: 200 }))
    await expect(request('/x')).rejects.toMatchObject({ code: 'invalid_response' })
  })

  it('handles the server being unreachable', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
    await expect(request('/x')).rejects.toMatchObject({ status: 0, code: 'network_error' })
  })
})

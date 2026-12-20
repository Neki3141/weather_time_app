import { vi } from 'vitest'

/** A fetch replacement that always answers with the given status + body. */
export function fakeFetch(status: number, body?: unknown) {
  const text = body === undefined ? null : typeof body === 'string' ? body : JSON.stringify(body)
  return vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit) => new Response(text, { status }))
}

/** A fetch replacement that fails like a server that is off (fetch throws TypeError). */
export function offlineFetch() {
  return vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit): Promise<Response> => {
    throw new TypeError('Failed to fetch')
  })
}

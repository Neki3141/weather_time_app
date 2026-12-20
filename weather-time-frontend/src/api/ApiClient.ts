import { ApiError } from './ApiError'
import type { TokenStore } from '../auth/TokenStore'

export const SESSION_EXPIRED = 'Session expired, please log in again'
export const SERVER_UNREACHABLE = 'Server not reachable'

/** What a proxy (Vite dev, a reverse proxy) answers when the backend behind it is down. */
const PROXY_DOWN = new Set([502, 503, 504])

/**
 * The one door for every call to our backend (same idea as api() in the old admin page).
 *
 * - adds `Authorization: Bearer <token>`
 * - turns FastAPI errors into ApiError with a readable message
 * - on 401 logs out (the token is missing or expired)
 *
 * fetch is passed in (dependency injection) so tests can fake the server.
 */
export class ApiClient {
  private tokens: TokenStore
  private fetchFn: typeof fetch

  constructor(tokens: TokenStore, fetchFn: typeof fetch = (...args) => fetch(...args)) {
    this.tokens = tokens
    this.fetchFn = fetchFn
  }

  get<T>(path: string): Promise<T> {
    return this.request<T>(path, {}, true)
  }

  send<T>(method: 'POST' | 'PUT' | 'PATCH', path: string, body: unknown): Promise<T> {
    return this.request<T>(path, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }, true)
  }

  async delete(path: string): Promise<void> {
    await this.request<void>(path, { method: 'DELETE' }, true)
  }

  /** Form body, no token. For login: a 401 there means "wrong password", not "session expired". */
  postForm<T>(path: string, form: URLSearchParams): Promise<T> {
    return this.request<T>(path, { method: 'POST', body: form }, false)
  }

  private async request<T>(path: string, init: RequestInit, auth: boolean): Promise<T> {
    const sentToken = this.tokens.token            // remember WHICH token this request used
    const headers = new Headers(init.headers)
    if (auth && sentToken) headers.set('Authorization', `Bearer ${sentToken}`)

    let response: Response
    try {
      response = await this.fetchFn(path, { ...init, headers })
    } catch {
      throw new ApiError(0, SERVER_UNREACHABLE)    // fetch itself failed: server off / no network
    }

    if (!response.ok) {
      const detail = await ApiClient.detail(response)
      if (auth && response.status === 401) {
        // Only log out if the token that failed is still the current one. A slow answer to a
        // request sent with an OLD token must not log out a session started after it.
        if (this.tokens.token === sentToken) this.tokens.clear(SESSION_EXPIRED)
        throw new ApiError(401, SESSION_EXPIRED)
      }
      if (detail === null && PROXY_DOWN.has(response.status)) throw new ApiError(response.status, SERVER_UNREACHABLE)
      throw new ApiError(response.status, detail ?? `Error ${response.status}`)
    }
    if (response.status === 204) return undefined as T   // DELETE: no body
    return (await response.json()) as T
  }

  /**
   * FastAPI puts the reason in "detail": a string (HTTPException) or a list (422 validation).
   * null when there is no usable detail (empty body, HTML from a proxy, ...).
   */
  private static async detail(response: Response): Promise<string | null> {
    try {
      const body = await response.json()
      if (typeof body.detail === 'string') return body.detail
      if (Array.isArray(body.detail)) return body.detail.map((d: { msg: string }) => d.msg).join('; ')
    } catch {
      // body wasn't JSON — fall through
    }
    return null
  }
}

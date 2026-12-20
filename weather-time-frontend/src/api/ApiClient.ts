import { ApiError } from './ApiError'
import type { TokenStore } from '../auth/TokenStore'

export const SESSION_EXPIRED = 'Session expired, please log in again'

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
    const headers = new Headers(init.headers)
    if (auth && this.tokens.token) headers.set('Authorization', `Bearer ${this.tokens.token}`)

    const response = await this.fetchFn(path, { ...init, headers })

    if (!response.ok) {
      const message = await ApiClient.errorMessage(response)
      if (auth && response.status === 401) {
        this.tokens.clear(SESSION_EXPIRED)
        throw new ApiError(401, SESSION_EXPIRED)
      }
      throw new ApiError(response.status, message)
    }
    if (response.status === 204) return undefined as T   // DELETE: no body
    return (await response.json()) as T
  }

  /** FastAPI puts the reason in "detail": a string (HTTPException) or a list (422 validation). */
  private static async errorMessage(response: Response): Promise<string> {
    try {
      const body = await response.json()
      if (typeof body.detail === 'string') return body.detail
      if (Array.isArray(body.detail)) return body.detail.map((d: { msg: string }) => d.msg).join('; ')
    } catch {
      // body wasn't JSON — fall through
    }
    return `Error ${response.status}`
  }
}

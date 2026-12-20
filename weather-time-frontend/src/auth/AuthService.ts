import { ApiError } from '../api/ApiError'
import type { ApiClient } from '../api/ApiClient'
import type { Me, TokenResponse } from '../api/types'
import type { TokenStore } from './TokenStore'

/** Logging in and out, and "who am I". */
export class AuthService {
  private api: ApiClient
  private tokens: TokenStore

  constructor(api: ApiClient, tokens: TokenStore) {
    this.api = api
    this.tokens = tokens
  }

  /** OAuth2 password flow: the backend wants a FORM body, not JSON. */
  async login(username: string, password: string): Promise<void> {
    let response: TokenResponse
    try {
      response = await this.api.postForm<TokenResponse>(
        '/api/auth/token',
        new URLSearchParams({ username, password }),
      )
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) throw new Error('Wrong username or password')
      if (e instanceof TypeError) throw new Error('Server not reachable')   // fetch itself failed
      throw e
    }
    this.tokens.set(response.access_token)
  }

  me(): Promise<Me> {
    return this.api.get<Me>('/api/me')
  }

  logout(): void {
    this.tokens.clear()
  }
}

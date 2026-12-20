import { Observable } from '../core/Observable'

/** The part of sessionStorage we use. Tests pass an in-memory version. */
export interface KeyValueStore {
  getItem(key: string): string | null
  setItem(key: string, value: string): void
  removeItem(key: string): void
}

const KEY = 'token'

/**
 * Holds the login token (a JWT) and, after a logout, the reason for it.
 *
 * sessionStorage, not localStorage: the token lives only as long as the tab.
 */
export class TokenStore extends Observable {
  private store: KeyValueStore
  private _token: string | null
  private _message = ''

  constructor(store: KeyValueStore) {
    super()
    this.store = store
    this._token = store.getItem(KEY)
  }

  get token(): string | null {
    return this._token
  }

  /** Why the user was logged out, e.g. "Session expired, please log in again". "" if none. */
  get message(): string {
    return this._message
  }

  set(token: string): void {
    this._token = token
    this._message = ''
    this.store.setItem(KEY, token)
    this.notify()
  }

  clear(message = ''): void {
    this._token = null
    this._message = message
    this.store.removeItem(KEY)
    this.notify()
  }
}

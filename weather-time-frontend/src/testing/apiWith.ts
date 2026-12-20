import { ApiClient } from '../api/ApiClient'
import { TokenStore } from '../auth/TokenStore'
import { MemoryStore } from './MemoryStore'
import { fakeFetch } from './fakeFetch'

/** An ApiClient (logged in as "abc") whose server always answers status + body. */
export function apiWith(status: number, body?: unknown) {
  const tokens = new TokenStore(new MemoryStore())
  tokens.set('abc')
  const fetchFn = fakeFetch(status, body)
  return { api: new ApiClient(tokens, fetchFn), fetchFn }
}

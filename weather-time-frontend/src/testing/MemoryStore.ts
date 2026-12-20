import type { KeyValueStore } from '../auth/TokenStore'

/** In-memory stand-in for sessionStorage, for tests. */
export class MemoryStore implements KeyValueStore {
  private data = new Map<string, string>()
  getItem(k: string) { return this.data.get(k) ?? null }
  setItem(k: string, v: string) { this.data.set(k, v) }
  removeItem(k: string) { this.data.delete(k) }
}

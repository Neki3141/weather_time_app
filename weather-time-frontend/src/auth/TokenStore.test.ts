import { describe, expect, test, vi } from 'vitest'
import { TokenStore } from './TokenStore'
import { MemoryStore } from '../testing/MemoryStore'

describe('TokenStore', () => {
  test('set saves the token and notifies once', () => {
    const store = new MemoryStore()
    const tokens = new TokenStore(store)
    const listener = vi.fn()
    tokens.subscribe(listener)

    tokens.set('abc')

    expect(tokens.token).toBe('abc')
    expect(store.getItem('token')).toBe('abc')
    expect(listener).toHaveBeenCalledTimes(1)
  })

  test('clear removes the token and remembers why', () => {
    const store = new MemoryStore()
    const tokens = new TokenStore(store)
    tokens.set('abc')

    tokens.clear('x')

    expect(tokens.token).toBeNull()
    expect(store.getItem('token')).toBeNull()
    expect(tokens.message).toBe('x')
  })

  test('set clears an old logout message', () => {
    const tokens = new TokenStore(new MemoryStore())
    tokens.clear('Session expired, please log in again')
    tokens.set('abc')
    expect(tokens.message).toBe('')
  })

  test('a new TokenStore reads the saved token back (page reload)', () => {
    const store = new MemoryStore()
    new TokenStore(store).set('abc')
    expect(new TokenStore(store).token).toBe('abc')
  })

  test('unsubscribe stops notifications', () => {
    const tokens = new TokenStore(new MemoryStore())
    const listener = vi.fn()
    const unsubscribe = tokens.subscribe(listener)
    unsubscribe()
    tokens.set('abc')
    expect(listener).not.toHaveBeenCalled()
  })
})

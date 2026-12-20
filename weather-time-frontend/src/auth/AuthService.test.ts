import { describe, expect, test } from 'vitest'
import { AuthService } from './AuthService'
import { TokenStore } from './TokenStore'
import { ApiClient } from '../api/ApiClient'
import { MemoryStore } from '../testing/MemoryStore'
import { fakeFetch, offlineFetch } from '../testing/fakeFetch'

function setup(fetchFn: typeof fetch) {
  const tokens = new TokenStore(new MemoryStore())
  return { auth: new AuthService(new ApiClient(tokens, fetchFn), tokens), tokens }
}

describe('AuthService', () => {
  test('login success saves the token', async () => {
    const fetchFn = fakeFetch(200, { access_token: 'jwt123', token_type: 'bearer' })
    const { auth, tokens } = setup(fetchFn)

    await auth.login('admin', 'pw')

    expect(tokens.token).toBe('jwt123')
    expect(fetchFn.mock.calls[0][0]).toBe('/api/auth/token')
    const body = fetchFn.mock.calls[0][1]?.body as URLSearchParams
    expect(body.get('username')).toBe('admin')
    expect(body.get('password')).toBe('pw')
  })

  test('wrong password rejects with a friendly message', async () => {
    const { auth, tokens } = setup(fakeFetch(401, { detail: 'Incorrect username or password' }))
    await expect(auth.login('admin', 'bad')).rejects.toThrow('Wrong username or password')
    expect(tokens.token).toBeNull()
  })

  test('server off rejects with "Server not reachable"', async () => {
    const { auth } = setup(offlineFetch())
    await expect(auth.login('admin', 'pw')).rejects.toThrow('Server not reachable')
  })

  test('logout clears the token', () => {
    const { auth, tokens } = setup(fakeFetch(200, {}))
    tokens.set('abc')
    auth.logout()
    expect(tokens.token).toBeNull()
    expect(tokens.message).toBe('')
  })

  test('backend down behind the proxy (empty 502) → "Server not reachable"', async () => {
    const { auth } = setup(fakeFetch(502, ''))
    await expect(auth.login('admin', 'pw')).rejects.toThrow('Server not reachable')
  })
})

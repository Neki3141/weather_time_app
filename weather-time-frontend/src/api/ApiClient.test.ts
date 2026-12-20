import { describe, expect, test } from 'vitest'
import { ApiClient } from './ApiClient'
import { ApiError } from './ApiError'
import { TokenStore } from '../auth/TokenStore'
import { MemoryStore } from '../testing/MemoryStore'
import { fakeFetch, offlineFetch } from '../testing/fakeFetch'

function setup(status: number, body?: unknown, token: string | null = 'abc') {
  const tokens = new TokenStore(new MemoryStore())
  if (token) tokens.set(token)
  const fetchFn = fakeFetch(status, body)
  return { api: new ApiClient(tokens, fetchFn), tokens, fetchFn }
}

function sentHeaders(fetchFn: ReturnType<typeof fakeFetch>) {
  return new Headers(fetchFn.mock.calls[0][1]?.headers)
}

describe('ApiClient', () => {
  test('adds bearer header', async () => {
    const { api, fetchFn } = setup(200, { ok: true })
    await api.get('/api/me')
    expect(fetchFn.mock.calls[0][0]).toBe('/api/me')
    expect(sentHeaders(fetchFn).get('Authorization')).toBe('Bearer abc')
  })

  test('returns the parsed JSON body', async () => {
    const { api } = setup(200, { username: 'kien' })
    await expect(api.get('/api/me')).resolves.toEqual({ username: 'kien' })
  })

  test('401 clears token with message', async () => {
    const { api, tokens } = setup(401, { detail: 'Not authenticated' })
    const error = await api.get('/api/settings').catch((e: unknown) => e)
    expect(error).toBeInstanceOf(ApiError)
    expect((error as ApiError).status).toBe(401)
    expect(tokens.token).toBeNull()
    expect(tokens.message).toBe('Session expired, please log in again')
  })

  test('string detail becomes the error message', async () => {
    const { api } = setup(409, { detail: 'Cannot delete the last place' })
    await expect(api.delete('/api/places/0')).rejects.toThrow('Cannot delete the last place')
  })

  test('422 detail array is joined with "; "', async () => {
    const { api } = setup(422, { detail: [{ msg: 'a' }, { msg: 'b' }] })
    const error = await api.send('PATCH', '/api/settings', {}).catch((e: unknown) => e)
    expect((error as ApiError).message).toBe('a; b')
    expect((error as ApiError).status).toBe(422)
  })

  test('non-JSON error body gives "Error <status>"', async () => {
    const { api } = setup(500, 'oops')
    await expect(api.get('/api/settings')).rejects.toThrow('Error 500')
  })

  test('204 returns undefined', async () => {
    const { api } = setup(204)
    await expect(api.delete('/api/places/1')).resolves.toBeUndefined()
  })

  test('send sets JSON content-type and body', async () => {
    const { api, fetchFn } = setup(200, {})
    await api.send('PATCH', '/api/settings', { layout: 2 })
    const init = fetchFn.mock.calls[0][1]!
    expect(init.method).toBe('PATCH')
    expect(sentHeaders(fetchFn).get('Content-Type')).toBe('application/json')
    expect(init.body).toBe('{"layout":2}')
  })

  test('postForm sends no auth header and keeps token on 401', async () => {
    const { api, tokens, fetchFn } = setup(401, { detail: 'Incorrect username or password' })
    const error = await api.postForm('/api/auth/token', new URLSearchParams({ username: 'a' })).catch((e: unknown) => e)
    expect((error as ApiError).status).toBe(401)
    expect(sentHeaders(fetchFn).has('Authorization')).toBe(false)
    expect(fetchFn.mock.calls[0][1]?.body).toBeInstanceOf(URLSearchParams)
    expect(tokens.token).toBe('abc')
  })

  test('server off (fetch throws) → ApiError 0 "Server not reachable"', async () => {
    const tokens = new TokenStore(new MemoryStore())
    const api = new ApiClient(tokens, offlineFetch())
    const error = await api.get('/api/settings').catch((e: unknown) => e)
    expect(error).toBeInstanceOf(ApiError)
    expect((error as ApiError).status).toBe(0)
    expect((error as ApiError).message).toBe('Server not reachable')
  })

  test.each([502, 503, 504])('proxy says %d with no JSON → "Server not reachable"', async (status) => {
    const { api } = setup(status, '')
    await expect(api.get('/api/settings')).rejects.toThrow('Server not reachable')
  })

  test('503 WITH a detail keeps the server message', async () => {
    const { api } = setup(503, { detail: 'no places configured' })
    await expect(api.get('/api/display')).rejects.toThrow('no places configured')
  })

  test('a late 401 from an old token does not log out a new session', async () => {
    const tokens = new TokenStore(new MemoryStore())
    tokens.set('old')
    let answer!: (r: Response) => void
    const slowFetch = async () => new Promise<Response>((resolve) => { answer = resolve })
    const api = new ApiClient(tokens, slowFetch)

    const pending = api.get('/api/settings').catch((e: unknown) => e)   // sent with "old"
    tokens.set('new')                                                    // user logged in again meanwhile
    answer(new Response('{"detail":"Not authenticated"}', { status: 401 }))
    await pending

    expect(tokens.token).toBe('new')
  })
})

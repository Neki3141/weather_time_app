import { describe, expect, test } from 'vitest'
import { resolveRoute } from './routes'

describe('resolveRoute', () => {
  test.each([
    ['/', false, '/login', true],
    ['/', true, '/dashboard', true],
    ['/dashboard', false, '/login', true],
    ['/login', true, '/dashboard', true],
    ['/dashboard', true, '/dashboard', false],
    ['/login', false, '/login', false],
    ['/nope', true, '/dashboard', true],
    ['/nope', false, '/login', true],
  ] as const)('%s, logged in %s → %s (redirect %s)', (path, loggedIn, page, redirect) => {
    expect(resolveRoute(path, loggedIn)).toEqual({ page, redirect })
  })
})

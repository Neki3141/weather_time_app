import { describe, expect, test, vi } from 'vitest'
import { Router } from './Router'

/**
 * A fake browser window: just enough of location + history + events for Router.
 * (Dependency injection again: Router takes the window in its constructor.)
 */
function fakeWindow(startPath: string) {
  const listeners: Record<string, () => void> = {}
  const win = {
    location: { pathname: startPath },
    history: {
      length: 1,
      pushState: vi.fn((_s: unknown, _t: string, url: string) => { win.location.pathname = url; win.history.length++ }),
      replaceState: vi.fn((_s: unknown, _t: string, url: string) => { win.location.pathname = url }),
    },
    addEventListener: (type: string, fn: () => void) => { listeners[type] = fn },
    /** Simulates the Back button: the browser changes the URL, then fires "popstate". */
    back(toPath: string) { win.location.pathname = toPath; listeners.popstate?.() },
  }
  return win
}

function setup(startPath: string) {
  const win = fakeWindow(startPath)
  const router = new Router(win as unknown as Window)
  const listener = vi.fn()
  router.subscribe(listener)
  return { win, router, listener }
}

describe('Router', () => {
  test('path is the current address', () => {
    const { router } = setup('/login')
    expect(router.path).toBe('/login')
  })

  test('navigate pushes a new history entry and notifies', () => {
    const { win, router, listener } = setup('/login')
    router.navigate('/dashboard')
    expect(router.path).toBe('/dashboard')
    expect(win.history.pushState).toHaveBeenCalledWith(null, '', '/dashboard')
    expect(listener).toHaveBeenCalledTimes(1)
  })

  test('navigate with replace changes the address without a new history entry', () => {
    const { win, router } = setup('/')
    router.navigate('/login', { replace: true })
    expect(router.path).toBe('/login')
    expect(win.history.replaceState).toHaveBeenCalledWith(null, '', '/login')
    expect(win.history.pushState).not.toHaveBeenCalled()
  })

  test('navigate to the page you are on does nothing', () => {
    const { win, router, listener } = setup('/dashboard')
    router.navigate('/dashboard')
    expect(win.history.pushState).not.toHaveBeenCalled()
    expect(listener).not.toHaveBeenCalled()
  })

  test('Back button (popstate) notifies so React re-renders', () => {
    const { win, router, listener } = setup('/dashboard')
    win.back('/login')
    expect(router.path).toBe('/login')
    expect(listener).toHaveBeenCalledTimes(1)
  })
})

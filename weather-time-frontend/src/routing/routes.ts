export type Route = '/login' | '/dashboard'

/**
 * Where should this path go, given the login state? (the "auth guard")
 *
 * Pure function — no browser needed — so it is easy to test.
 * `redirect: true` means the address bar must change to `page`.
 */
export function resolveRoute(path: string, loggedIn: boolean): { page: Route; redirect: boolean } {
  const page: Route = loggedIn ? '/dashboard' : '/login'
  return { page, redirect: path !== page }
}

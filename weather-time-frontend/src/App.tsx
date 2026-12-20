import { useEffect } from 'react'
import { useServices } from './app/ServicesContext'
import { useObservable } from './hooks/useObservable'
import { resolveRoute } from './routing/routes'
import LoginPage from './pages/LoginPage/LoginPage'
import DashboardPage from './pages/DashboardPage/DashboardPage'

/** Picks the page from the address bar + login state, and fixes the address bar if needed. */
export default function App() {
  const { router, tokens } = useServices()
  useObservable(router)
  useObservable(tokens)

  const { page, redirect } = resolveRoute(router.path, tokens.token !== null)

  useEffect(() => {
    if (redirect) router.navigate(page, { replace: true })
  }, [redirect, page, router])

  return page === '/dashboard' ? <DashboardPage /> : <LoginPage />
}

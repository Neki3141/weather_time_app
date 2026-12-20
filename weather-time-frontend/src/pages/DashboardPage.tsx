import { useServices } from '../app/ServicesContext'

/** Placeholder: Task 4 builds the real dashboard frame. */
export default function DashboardPage() {
  const { auth } = useServices()
  return (
    <main>
      <h1>Dashboard</h1>
      <button type="button" onClick={() => auth.logout()}>Log out</button>
    </main>
  )
}

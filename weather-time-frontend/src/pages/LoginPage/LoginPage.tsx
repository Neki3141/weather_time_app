import { useState, type FormEvent } from 'react'
import { useServices } from '../../app/ServicesContext'
import Card from '../../components/Card/Card'
import styles from './LoginPage.module.css'

export default function LoginPage() {
  const { auth, tokens } = useServices()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function onSubmit(event: FormEvent) {
    event.preventDefault()               // no old-style form submit (page reload)
    setBusy(true)
    setError('')
    try {
      await auth.login(username, password)
      // The token changed → App re-renders and moves us to /dashboard.
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setPassword('')                    // don't leave the password sitting in the page
      setBusy(false)
    }
  }

  const message = error || tokens.message

  return (
    <main className={styles.page}>
      <h1>Weather Clock</h1>
      <Card title="Log in">
        <form className={styles.form} onSubmit={onSubmit}>
          <input
            placeholder="username"
            autoComplete="username"
            required
            value={username}
            onChange={(e) => setUsername(e.target.value)}
          />
          <input
            type="password"
            placeholder="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          <div className="row">
            <button className="primary" disabled={busy}>{busy ? 'Logging in…' : 'Log in'}</button>
            {message && <span className="error">{message}</span>}
          </div>
        </form>
      </Card>
    </main>
  )
}

import { useEffect, useState } from 'react'
import { useServices } from '../../app/ServicesContext'
import styles from './UserBar.module.css'

/** "Logged in as <name>" + Log out. Asking /api/me also catches an expired token early. */
export default function UserBar() {
  const { auth } = useServices()
  const [username, setUsername] = useState<string | null>(null)

  useEffect(() => {
    let alive = true
    auth.me()
      .then((me) => { if (alive) setUsername(me.username) })
      .catch(() => { /* a 401 already logged us out; anything else: just no name */ })
    return () => { alive = false }
  }, [auth])

  return (
    <div className={styles.bar}>
      <span>Logged in as <b>{username ?? '…'}</b></span>
      <button type="button" onClick={() => auth.logout()}>Log out</button>
    </div>
  )
}

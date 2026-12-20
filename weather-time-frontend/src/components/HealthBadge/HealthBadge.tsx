import { useEffect, useState } from 'react'
import { useServices } from '../../app/ServicesContext'
import styles from './HealthBadge.module.css'

type State = 'checking' | 'up' | 'down'

const LABEL: Record<State, string> = { checking: 'checking…', up: 'OK', down: 'down' }

/** "● Server: OK / down", checked once when the page opens. */
export default function HealthBadge() {
  const { health } = useServices()
  const [state, setState] = useState<State>('checking')

  useEffect(() => {
    let alive = true                                  // ignore the answer if we unmounted
    health.check().then((up) => { if (alive) setState(up ? 'up' : 'down') })
    return () => { alive = false }
  }, [health])

  // styles.up / styles.down only exist for those states; checking → no extra class
  const stateClass = state === 'checking' ? '' : styles[state]
  return (
    <p className={`${styles.badge} ${stateClass}`}>
      <span className={styles.dot} aria-hidden="true" />
      Server: <span className={styles.label}>{LABEL[state]}</span>
    </p>
  )
}

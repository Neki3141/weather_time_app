import { useState } from 'react'
import { useServices } from '../../app/ServicesContext'
import { ScreenBuilder, type ScreenModel } from '../../screen/ScreenBuilder'
import OledScreen from '../OledScreen/OledScreen'
import styles from './DisplayPanel.module.css'

const builder = new ScreenBuilder()

interface Snapshot {
  screen: ScreenModel
  serverTime: string
}

/**
 * The Display button + a snapshot of what the clock shows.
 * Each press = ONE GET /api/display. No timers, no polling.
 */
export default function DisplayPanel() {
  const { display } = useServices()
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function onPress() {
    setBusy(true)
    setError('')
    try {
      const data = await display.get()
      setSnapshot({
        screen: builder.build(data),
        serverTime: new Date(data.utc * 1000).toLocaleTimeString(),
      })
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))   // keep the last snapshot
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className={styles.panel}>
      <div className="row">
        <button type="button" className="primary" disabled={busy} onClick={onPress}>
          {busy ? 'Loading…' : snapshot ? 'Refresh display' : 'Display'}
        </button>
      </div>
      {snapshot && (
        <>
          <OledScreen screen={snapshot.screen} />
          <p className={styles.meta}>Snapshot at server time {snapshot.serverTime}</p>
        </>
      )}
      {error && <p className="error">{error}</p>}
    </div>
  )
}

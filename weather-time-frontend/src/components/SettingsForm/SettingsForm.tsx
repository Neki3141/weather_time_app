import { useState, type FormEvent } from 'react'
import { useServices } from '../../app/ServicesContext'
import type { LayoutId, Settings } from '../../api/types'
import styles from './SettingsForm.module.css'

type Status = { text: string; kind: 'muted' | 'ok' | 'error' }

/** Layout 1/2, rotate and poll. Ranges match the server (schemas.SettingsUpdate). */
export default function SettingsForm({ initial }: { initial: Settings }) {
  const { settings } = useServices()
  const [layout, setLayout] = useState<LayoutId>(initial.layout)
  const [rotate, setRotate] = useState(String(initial.rotate))   // inputs hold text…
  const [poll, setPoll] = useState(String(initial.poll))
  const [status, setStatus] = useState<Status>({ text: '', kind: 'muted' })
  const [busy, setBusy] = useState(false)

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setStatus({ text: 'Saving…', kind: 'muted' })
    try {
      // …so convert to numbers: the server rejects "2" (Literal[1, 2] wants the number 2)
      await settings.update({ layout, rotate: Number(rotate), poll: Number(poll) })
      setStatus({ text: 'Saved ✓', kind: 'ok' })
    } catch (e) {
      setStatus({ text: e instanceof Error ? e.message : String(e), kind: 'error' })
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className={styles.form} onSubmit={onSubmit}>
      <fieldset className={styles.layouts}>
        <legend>Layout</legend>
        {([1, 2] as const).map((n) => (
          <label key={n}>
            <input type="radio" name="layout" checked={layout === n} onChange={() => setLayout(n)} />{' '}
            {n === 1 ? '1 place' : '2 places'}
          </label>
        ))}
      </fieldset>

      <div>
        <label className={styles.field}>
          Rotate every
          <input type="number" min={2} max={60} required value={rotate} onChange={(e) => setRotate(e.target.value)} />
          s
        </label>
        <div className={styles.hint}>2-60 s · switches place in layout 1 with 2 places</div>
      </div>

      <div>
        <label className={styles.field}>
          Poll every
          <input type="number" min={5} max={300} required value={poll} onChange={(e) => setPoll(e.target.value)} />
          s
        </label>
        <div className={styles.hint}>5-300 s · how often the clock asks the server</div>
      </div>

      <div className="row">
        <button className="primary" disabled={busy}>Save</button>
        <span className={status.kind}>{status.text}</span>
      </div>
    </form>
  )
}

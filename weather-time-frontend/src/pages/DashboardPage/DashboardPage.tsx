import { useEffect, useState } from 'react'
import { useServices } from '../../app/ServicesContext'
import type { PlaceRow, Settings } from '../../api/types'
import Card from '../../components/Card/Card'
import HealthBadge from '../../components/HealthBadge/HealthBadge'
import SettingsForm from '../../components/SettingsForm/SettingsForm'
import UserBar from '../../components/UserBar/UserBar'

export default function DashboardPage() {
  const { settings } = useServices()
  const [initial, setInitial] = useState<Settings | null>(null)
  const [, setPlaces] = useState<PlaceRow[]>([])   // shown in Task 6
  const [error, setError] = useState('')

  // One GET /api/settings when the page opens: the form's starting values + the places.
  useEffect(() => {
    let alive = true
    settings.get()
      .then((s) => { if (alive) { setInitial(s); setPlaces(s.places) } })
      .catch((e: Error) => { if (alive) setError(e.message) })
    return () => { alive = false }
  }, [settings])

  return (
    <main>
      <h1>Weather Clock</h1>
      <HealthBadge />
      <UserBar />
      {error && <p className="error">{error}</p>}

      <Card title="Display">
        {initial ? <SettingsForm initial={initial} /> : <p className="muted">Loading…</p>}
      </Card>

      <Card title="Places">
        <p className="muted">Places and city search go here.</p>
      </Card>

      <Card title="Preview">
        <p className="muted">The clock preview goes here.</p>
      </Card>
    </main>
  )
}

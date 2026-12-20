import { useCallback, useEffect, useState } from 'react'
import { useServices } from '../../app/ServicesContext'
import type { PlaceRow, Settings } from '../../api/types'
import Card from '../../components/Card/Card'
import CitySearch from '../../components/CitySearch/CitySearch'
import DisplayPanel from '../../components/DisplayPanel/DisplayPanel'
import HealthBadge from '../../components/HealthBadge/HealthBadge'
import PlacesList from '../../components/PlacesList/PlacesList'
import SettingsForm from '../../components/SettingsForm/SettingsForm'
import UserBar from '../../components/UserBar/UserBar'

type Message = { text: string; kind: 'muted' | 'error' | 'ok' }

export default function DashboardPage() {
  const { settings } = useServices()
  const [initial, setInitial] = useState<Settings | null>(null)
  const [places, setPlaces] = useState<PlaceRow[]>([])
  const [error, setError] = useState('')
  const [placesMsg, setPlacesMsg] = useState<Message>({ text: '', kind: 'muted' })

  // One GET /api/settings when the page opens: the form's starting values + the places.
  useEffect(() => {
    let alive = true
    settings.get()
      .then((s) => { if (alive) { setInitial(s); setPlaces(s.places) } })
      .catch((e: Error) => { if (alive) setError(e.message) })
    return () => { alive = false }
  }, [settings])

  // After a place change: reload ONLY the list, so unsaved edits in the settings form stay.
  const placesChanged = useCallback(async (text: string) => {
    setPlacesMsg({ text, kind: 'ok' })
    try {
      setPlaces((await settings.get()).places)
    } catch (e) {
      setPlacesMsg({ text: e instanceof Error ? e.message : String(e), kind: 'error' })
    }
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
        <PlacesList
          places={places}
          onChanged={placesChanged}
          onError={(text) => setPlacesMsg({ text, kind: 'error' })}
        />
        <CitySearch
          onChanged={placesChanged}
          onMessage={(text, kind) => setPlacesMsg({ text, kind })}
        />
        {placesMsg.text && <p className={placesMsg.kind}>{placesMsg.text}</p>}
      </Card>

      <Card title="Preview">
        <DisplayPanel />
      </Card>
    </main>
  )
}

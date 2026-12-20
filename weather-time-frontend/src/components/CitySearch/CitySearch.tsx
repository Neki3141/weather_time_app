import { useState, type FormEvent } from 'react'
import { useServices } from '../../app/ServicesContext'
import type { City, Slot } from '../../api/types'
import { MAX_LABEL } from '../../services/PlacesService'
import styles from './CitySearch.module.css'

interface Props {
  onChanged(message: string): void                          // a place was set
  onMessage(message: string, kind: 'muted' | 'error'): void // progress / errors
}

/** Search a city, then put one result in Place 1 or Place 2. */
export default function CitySearch({ onChanged, onMessage }: Props) {
  const { places } = useServices()
  const [q, setQ] = useState('')
  const [label, setLabel] = useState('')
  const [results, setResults] = useState<City[]>([])
  const [lastQuery, setLastQuery] = useState('')   // what was typed for these results (PlaceIn.query)
  const [busy, setBusy] = useState(false)       // searching
  const [saving, setSaving] = useState(false)   // putting a city in a slot

  async function onSearch(event: FormEvent) {
    event.preventDefault()
    const query = q.trim()
    setResults([])
    setBusy(true)
    onMessage('Searching…', 'muted')
    try {
      const found = await places.search(query)
      setResults(found)
      setLastQuery(query)
      onMessage(found.length ? '' : 'No city found', 'muted')
    } catch (e) {
      onMessage(e instanceof Error ? e.message : String(e), 'error')   // e.g. 502 OWM down
    } finally {
      setBusy(false)
    }
  }

  async function choose(position: Slot, city: City) {
    setSaving(true)                                // locks the → Place buttons + Search
    try {
      const saved = await places.set(position, city, label, lastQuery)
      setResults([])
      setQ('')
      setLabel('')
      onChanged(`Place ${position + 1} is now ${saved.label} ✓`)   // the server stores it UPPERCASE
    } catch (e) {
      onMessage(e instanceof Error ? e.message : String(e), 'error')
    } finally {
      setSaving(false)
    }
  }

  return (
    <>
      <form className={styles.form} onSubmit={onSearch}>
        <input placeholder="Search a city, e.g. hanoi" required value={q} onChange={(e) => setQ(e.target.value)} />
        <input
          placeholder={`Label (optional, max ${MAX_LABEL})`}
          maxLength={MAX_LABEL}
          value={label}
          onChange={(e) => setLabel(e.target.value)}
        />
        <div className="row">
          <button className="primary" disabled={busy || saving}>{busy ? 'Searching…' : 'Search'}</button>
        </div>
      </form>

      {results.length > 0 && (
        <ul className={styles.results}>
          {results.map((c) => (
            <li key={`${c.lat},${c.lon}`} className={styles.result}>
              <div>
                {c.name}, {c.country}{' '}
                <span className={styles.coords}>({c.lat.toFixed(2)}, {c.lon.toFixed(2)})</span>
              </div>
              <div className={styles.actions}>
                <button type="button" disabled={saving} onClick={() => choose(0, c)}>→ Place 1</button>
                <button type="button" disabled={saving} onClick={() => choose(1, c)}>→ Place 2</button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </>
  )
}

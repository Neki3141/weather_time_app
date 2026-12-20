import { useServices } from '../../app/ServicesContext'
import type { PlaceRow, Slot } from '../../api/types'
import styles from './PlacesList.module.css'

interface Props {
  places: PlaceRow[]
  onChanged(message: string): void   // after a change: the page shows this and reloads the list
  onError(message: string): void
}

/** The two slots: "LABEL (CC)" + Remove, or "empty". */
export default function PlacesList({ places, onChanged, onError }: Props) {
  const { places: service } = useServices()

  async function remove(position: Slot) {
    try {
      await service.remove(position)
      onChanged(`Place ${position + 1} removed`)
    } catch (e) {
      onError(e instanceof Error ? e.message : String(e))   // e.g. 409 "Cannot delete the last place"
    }
  }

  return (
    <ol className={styles.list}>
      {([0, 1] as const).map((position) => {
        const p = places.find((x) => x.position === position)
        return (
          <li key={position} className={styles.slot}>
            <span className={styles.number}>{position + 1}</span>
            {p ? (
              <>
                {/* React text, never HTML → a city name can't inject a <script> */}
                <span className={styles.label}>{p.label} <span className={styles.country}>({p.country})</span></span>
                <button type="button" onClick={() => remove(position)}>Remove</button>
              </>
            ) : (
              <span className={styles.empty}>empty</span>
            )}
          </li>
        )
      })}
    </ol>
  )
}

import type { ScreenModel } from '../../screen/ScreenBuilder'
import PlaceColumn from './PlaceColumn'
import PlaceFull from './PlaceFull'
import styles from './OledScreen.module.css'

/** The clock screen: picks layout 1 (one place) or layout 2 (two columns). */
export default function OledScreen({ screen }: { screen: ScreenModel }) {
  if (screen.places.length === 0) {
    return <div className={`${styles.screen} ${styles.empty}`}>No places configured.</div>
  }
  return (
    <div className={styles.screen} aria-label="Clock display preview">
      {screen.layout === 2 ? (
        <div className={styles.columns}>
          {screen.places.map((p) => <PlaceColumn key={p.city} place={p} />)}
        </div>
      ) : (
        <PlaceFull place={screen.places[0]} />
      )}
    </div>
  )
}

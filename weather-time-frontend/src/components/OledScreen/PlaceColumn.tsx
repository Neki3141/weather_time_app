import type { PlaceScreen } from '../../screen/ScreenBuilder'
import styles from './OledScreen.module.css'

/** Layout 2: one of the two columns — same arrangement as TwoPlaceLayout.cpp. */
export default function PlaceColumn({ place: p }: { place: PlaceScreen }) {
  return (
    <div className={styles.column}>
      <div className={`${styles.columnHeader} ${styles.upper}`}>{p.city}</div>
      <div className={`${styles.muted} ${styles.upper}`}>{p.date}</div>
      <div className={styles.columnTime}>{p.time}</div>
      <div className={styles.weather}>
        <span className={styles.smallIcon} aria-hidden="true">{p.icon}</span>
        <div>
          <div className={styles.temp}>{p.temp}</div>
          <div className={`${styles.muted} ${styles.upper}`}>{p.status}</div>
        </div>
      </div>
    </div>
  )
}

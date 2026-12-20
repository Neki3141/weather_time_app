import type { PlaceScreen } from '../../screen/ScreenBuilder'
import styles from './OledScreen.module.css'

/** Layout 1: one place across the whole screen — same arrangement as OnePlaceLayout.cpp. */
export default function PlaceFull({ place: p }: { place: PlaceScreen }) {
  return (
    <div className={styles.full}>
      <div className={`${styles.header} ${styles.upper}`}>
        <span>{p.city}</span>
        <span>{p.date}</span>
      </div>
      <div className={styles.body}>
        <span className={styles.bigTime}>{p.time}</span>
        <span className={styles.side}>
          <span className={styles.bigIcon} aria-hidden="true">{p.icon}</span>
          <span className={styles.temp}>{p.temp}C</span>
        </span>
      </div>
      <div className={`${styles.footer} ${styles.upper}`}>
        <span>{p.status}</span>
        <span className={styles.muted}>{p.details}</span>
      </div>
    </div>
  )
}

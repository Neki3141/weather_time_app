import type { ReactNode } from 'react'
import styles from './Card.module.css'

/** A titled box for one section. */
export default function Card({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className={styles.card}>
      <h2 className={styles.title}>{title}</h2>
      {children}
    </section>
  )
}

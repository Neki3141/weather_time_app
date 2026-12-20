import type { DisplayPayload, DisplayPlace } from '../api/types'
import { LocalTime } from './LocalTime'
import { chooseView } from './Schedule'
import { formatTemp, iconEmoji, iconFor } from './Weather'

/** One place, with every text already formatted — the UI only has to show it. */
export interface PlaceScreen {
  city: string
  date: string      // "SUN 20 DEC"
  time: string      // "21:11"
  icon: string      // emoji
  temp: string      // "+7°"
  status: string    // "CLOUDY"
  details: string   // "H 9° · L 3° · HUM 82%"
}

/** What the clock shows: layout 1 (one place, big) or layout 2 (two columns). */
export interface ScreenModel {
  layout: 1 | 2
  places: PlaceScreen[]
}

/**
 * Turns the /api/display JSON into a ScreenModel (like the firmware's Renderer picks a
 * layout and builds the texts). Pure: data in → data out, so it is fully tested.
 */
export class ScreenBuilder {
  /** What the clock shows at the moment the server sent `p` (its `utc`). */
  build(p: DisplayPayload): ScreenModel {
    if (p.places.length === 0) return { layout: 1, places: [] }
    const { twoPlaces, indices } = chooseView(p, p.utc)
    return {
      layout: twoPlaces ? 2 : 1,
      places: indices.map((i) => this.place(p.places[i], p.utc)),
    }
  }

  private place(p: DisplayPlace, utc: number): PlaceScreen {
    const local = LocalTime.fromUtc(utc, p.tz)
    return {
      city: p.city,
      date: local.date(),
      time: local.hhmm(),
      icon: iconEmoji(iconFor(p.icon, p.status)),
      temp: `${formatTemp(p.temp)}°`,
      status: p.status,
      details: `H ${p.hi}° · L ${p.lo}° · HUM ${p.hum}%`,
    }
  }
}

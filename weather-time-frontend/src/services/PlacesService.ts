import type { ApiClient } from '../api/ApiClient'
import type { City, PlaceIn, PlaceRow, Slot } from '../api/types'

export const MAX_LABEL = 16   // the OLED label limit (schemas.PlaceIn.label)

/** City search and the two place slots (0 = Place 1, 1 = Place 2). */
export class PlacesService {
  private api: ApiClient

  constructor(api: ApiClient) {
    this.api = api
  }

  /** Up to 5 matching cities. URLSearchParams escapes spaces: "ho chi minh" → q=ho+chi+minh */
  search(q: string): Promise<City[]> {
    return this.api.get<City[]>('/api/places/search?' + new URLSearchParams({ q }))
  }

  /** Put `city` in a slot. Empty label → the city name; always at most 16 characters. */
  set(position: Slot, city: City, label: string, query: string): Promise<PlaceRow> {
    const body: PlaceIn = {
      label: (label.trim() || city.name).slice(0, MAX_LABEL),
      query,
      lat: city.lat,
      lon: city.lon,
      country: city.country,
    }
    return this.api.send<PlaceRow>('PUT', `/api/places/${position}`, body)
  }

  remove(position: Slot): Promise<void> {
    return this.api.delete(`/api/places/${position}`)
  }
}

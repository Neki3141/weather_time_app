/**
 * Shapes of the JSON the backend sends and accepts.
 * Mirrors weather-time-backend/app/schemas.py and the responses in main.py.
 */

export type LayoutId = 1 | 2
export type Slot = 0 | 1

/** A configured place, as in GET /api/settings → places. */
export interface PlaceRow {
  id: number
  position: Slot
  label: string
  query: string
  lat: number
  lon: number
  country: string
}

/** GET /api/settings */
export interface Settings {
  id: number
  layout: LayoutId
  rotate: number
  poll: number
  places: PlaceRow[]
}

/** PATCH /api/settings body: only the fields you want to change. */
export type SettingsPatch = Partial<Pick<Settings, 'layout' | 'rotate' | 'poll'>>

/** One result of GET /api/places/search */
export interface City {
  name: string
  country: string
  lat: number
  lon: number
}

/** PUT /api/places/{position} body */
export interface PlaceIn {
  label: string
  query: string
  lat: number
  lon: number
  country: string
}

/** GET /api/me */
export interface Me {
  username: string
  created_at: string
}

/** POST /api/auth/token */
export interface TokenResponse {
  access_token: string
  token_type: string
}

/** One place in contract v1 (what the Arduino draws). */
export interface DisplayPlace {
  city: string
  tz: number
  temp: number
  hi: number
  lo: number
  hum: number
  icon: string
  status: string
}

/** GET /api/display — contract v1. */
export interface DisplayPayload {
  v: 1
  layout: LayoutId
  rotate: number
  poll: number
  utc: number
  places: DisplayPlace[]
}

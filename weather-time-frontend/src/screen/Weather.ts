/** Which icon the OLED shows. Same set as the firmware's IconId. */
export type IconId =
  | 'sun' | 'moon' | 'partlyCloudy' | 'cloud' | 'drizzle'
  | 'rain' | 'storm' | 'snow' | 'fog' | 'unknown'

/** OpenWeatherMap icon code ("04d") + status word → icon. Port of firmware Weather::icon. */
export function iconFor(code: string, status: string): IconId {
  if (code.length < 2) return 'unknown'
  const n = Number(code.slice(0, 2))
  const night = code[2] === 'n'
  switch (n) {
    case 1: return night ? 'moon' : 'sun'
    case 2: return 'partlyCloudy'
    case 3:
    case 4: return 'cloud'
    case 9: return status.startsWith('DRIZZLE') ? 'drizzle' : 'rain'
    case 10: return 'rain'
    case 11: return 'storm'
    case 13: return 'snow'
    case 50: return 'fog'
    default: return 'unknown'
  }
}

/** "+7" for 1..9 (so a short number doesn't look lonely), else plain. Clamped to -99..999. */
export function formatTemp(t: number): string {
  const c = Math.min(999, Math.max(-99, Math.round(t)))
  return c > 0 && c < 10 ? `+${c}` : String(c)
}

const EMOJI: Record<IconId, string> = {
  sun: '☀️', moon: '🌙', partlyCloudy: '⛅', cloud: '☁️', drizzle: '🌦️',
  rain: '🌧️', storm: '⛈️', snow: '❄️', fog: '🌫️', unknown: '❓',
}

/** The emoji the web preview shows for an icon (the OLED draws bitmaps instead). */
export function iconEmoji(id: IconId): string {
  return EMOJI[id]
}

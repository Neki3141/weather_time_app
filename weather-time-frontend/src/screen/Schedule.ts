import type { DisplayPayload } from '../api/types'

/** The firmware accepts rotate 3..60 s (DisplayData.cpp:33), a bit tighter than the server's 2..60. */
export const clampRotate = (rotate: number) => Math.min(60, Math.max(3, rotate))

/**
 * Which place(s) to draw at server time `nowUtc` — the same rule as the Arduino:
 * - layout 2 needs exactly 2 places, otherwise layout 1 is drawn (WeatherClockApp.cpp)
 * - layout 1 with 2 places switches by server time: floor(utc / rotate) % count
 *   (DisplayData.cpp:49-50), so the snapshot shows the place the clock shows right then
 */
export function chooseView(p: DisplayPayload, nowUtc: number): { twoPlaces: boolean; indices: number[] } {
  const count = p.places.length
  if (p.layout === 2 && count === 2) return { twoPlaces: true, indices: [0, 1] }
  if (count < 2) return { twoPlaces: false, indices: [0] }
  return { twoPlaces: false, indices: [Math.floor(nowUtc / clampRotate(p.rotate)) % count] }
}

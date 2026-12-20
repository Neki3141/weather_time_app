import { describe, expect, test } from 'vitest'
import { formatTemp, iconEmoji, iconFor, type IconId } from './Weather'

describe('iconFor (port of firmware Weather::icon)', () => {
  test.each([
    ['01d', 'CLEAR', 'sun'],
    ['01n', 'CLEAR', 'moon'],
    ['02d', 'CLOUDY', 'partlyCloudy'],
    ['03d', 'CLOUDY', 'cloud'],
    ['04n', 'CLOUDY', 'cloud'],
    ['09d', 'DRIZZLE', 'drizzle'],
    ['09d', 'RAIN', 'rain'],
    ['10d', 'RAIN', 'rain'],
    ['11d', 'STORM', 'storm'],
    ['13d', 'SNOW', 'snow'],
    ['50d', 'FOG', 'fog'],
    ['', '', 'unknown'],
    ['99d', '', 'unknown'],
  ])('%s %s → %s', (code, status, icon) => {
    expect(iconFor(code, status)).toBe(icon)
  })
})

describe('formatTemp', () => {
  test.each([
    [7, '+7'],
    [12, '12'],
    [0, '0'],
    [-3, '-3'],
    [-150, '-99'],
    [1500, '999'],
  ])('%d → %s', (t, text) => {
    expect(formatTemp(t)).toBe(text)
  })
})

describe('iconEmoji', () => {
  test('every icon has an emoji', () => {
    const all: IconId[] = ['sun', 'moon', 'partlyCloudy', 'cloud', 'drizzle', 'rain', 'storm', 'snow', 'fog', 'unknown']
    expect(all.map(iconEmoji)).toEqual(['☀️', '🌙', '⛅', '☁️', '🌦️', '🌧️', '⛈️', '❄️', '🌫️', '❓'])
  })
})

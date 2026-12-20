import { describe, expect, test } from 'vitest'
import { ScreenBuilder } from './ScreenBuilder'
import type { DisplayPayload, DisplayPlace } from '../api/types'

const amsterdam: DisplayPlace = { city: 'AMSTERDAM', tz: 3600, temp: 7, hi: 9, lo: 3, hum: 82, icon: '04d', status: 'CLOUDY' }
const hanoi: DisplayPlace = { city: 'HANOI', tz: 25200, temp: 14, hi: 16, lo: 12, hum: 56, icon: '01n', status: 'CLEAR' }

const payload = (layout: 1 | 2, places: DisplayPlace[], utc = 0): DisplayPayload =>
  ({ v: 1, layout, rotate: 10, poll: 30, utc, places })

const builder = new ScreenBuilder()

describe('ScreenBuilder', () => {
  test('layout 1 turns one place into ready-to-show text', () => {
    const screen = builder.build(payload(1, [amsterdam]))
    expect(screen.layout).toBe(1)
    expect(screen.places).toEqual([{
      city: 'AMSTERDAM',
      date: 'THU 01 JAN',
      time: '01:00',
      icon: '☁️',
      temp: '+7°',
      status: 'CLOUDY',
      details: 'H 9° · L 3° · HUM 82%',
    }])
  })

  test('layout 2 with 2 places shows both, each in its own time zone', () => {
    const screen = builder.build(payload(2, [amsterdam, hanoi]))
    expect(screen.layout).toBe(2)
    expect(screen.places.map((p) => [p.city, p.time, p.icon])).toEqual([
      ['AMSTERDAM', '01:00', '☁️'],
      ['HANOI', '07:00', '🌙'],
    ])
  })

  test('layout 2 with only 1 place falls back to layout 1 (like the Arduino)', () => {
    const screen = builder.build(payload(2, [amsterdam]))
    expect(screen.layout).toBe(1)
    expect(screen.places).toHaveLength(1)
  })

  test('layout 1 with 2 places shows the one the clock shows at that second', () => {
    expect(builder.build(payload(1, [amsterdam, hanoi], 0)).places[0].city).toBe('AMSTERDAM')
    expect(builder.build(payload(1, [amsterdam, hanoi], 10)).places[0].city).toBe('HANOI')
  })

  test('unknown weather code gets a question mark', () => {
    const screen = builder.build(payload(1, [{ ...amsterdam, icon: '' }]))
    expect(screen.places[0].icon).toBe('❓')
  })

  test('no places → empty screen', () => {
    expect(builder.build(payload(1, [])).places).toEqual([])
  })
})

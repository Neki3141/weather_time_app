import { describe, expect, test } from 'vitest'
import { chooseView, clampRotate } from './Schedule'
import type { DisplayPayload, DisplayPlace } from '../api/types'

const place = (city: string): DisplayPlace =>
  ({ city, tz: 0, temp: 7, hi: 9, lo: 3, hum: 82, icon: '04d', status: 'CLOUDY' })

const payload = (layout: 1 | 2, count: number, rotate = 10): DisplayPayload =>
  ({ v: 1, layout, rotate, poll: 30, utc: 0, places: ['A', 'B'].slice(0, count).map(place) })

describe('clampRotate (like the firmware, not the server)', () => {
  test('rotate is kept within 3..60', () => {
    expect(clampRotate(2)).toBe(3)
    expect(clampRotate(10)).toBe(10)
    expect(clampRotate(99)).toBe(60)
  })
})

describe('chooseView', () => {
  test('layout 2 with 2 places → both columns', () => {
    expect(chooseView(payload(2, 2), 0)).toEqual({ twoPlaces: true, indices: [0, 1] })
  })

  test('layout 2 with 1 place → layout 1', () => {
    expect(chooseView(payload(2, 1), 0)).toEqual({ twoPlaces: false, indices: [0] })
  })

  test('layout 1 with 2 places rotates by server time', () => {
    const p = payload(1, 2, 10)
    expect(chooseView(p, 0).indices).toEqual([0])
    expect(chooseView(p, 10).indices).toEqual([1])
    expect(chooseView(p, 25).indices).toEqual([0])
  })

  test('rotate below the firmware minimum is clamped before rotating', () => {
    const p = payload(1, 2, 2)                    // firmware treats 2 as 3
    expect(chooseView(p, 3).indices).toEqual([1])
  })
})

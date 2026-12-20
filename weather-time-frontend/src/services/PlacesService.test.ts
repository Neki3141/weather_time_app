import { describe, expect, test } from 'vitest'
import { PlacesService } from './PlacesService'
import { apiWith } from '../testing/apiWith'
import type { City } from '../api/types'

const hanoi: City = { name: 'Hanoi', country: 'VN', lat: 21.03, lon: 105.85 }

function sentBody(fetchFn: ReturnType<typeof apiWith>['fetchFn']) {
  return JSON.parse(fetchFn.mock.calls[0][1]?.body as string)
}

describe('PlacesService', () => {
  test('search escapes the query', async () => {
    const { api, fetchFn } = apiWith(200, [])
    await new PlacesService(api).search('ho chi minh')
    expect(fetchFn.mock.calls[0][0]).toBe('/api/places/search?q=ho+chi+minh')
  })

  test('set PUTs the city to the slot', async () => {
    const { api, fetchFn } = apiWith(200, {})
    await new PlacesService(api).set(1, hanoi, 'HOME', 'hanoi')
    expect(fetchFn.mock.calls[0][0]).toBe('/api/places/1')
    expect(fetchFn.mock.calls[0][1]?.method).toBe('PUT')
    expect(sentBody(fetchFn)).toEqual({ label: 'HOME', query: 'hanoi', lat: 21.03, lon: 105.85, country: 'VN' })
  })

  test('blank label falls back to the city name', async () => {
    const { api, fetchFn } = apiWith(200, {})
    await new PlacesService(api).set(0, hanoi, '   ', 'hanoi')
    expect(sentBody(fetchFn).label).toBe('Hanoi')
  })

  test('label is cut to 16 characters', async () => {
    const { api, fetchFn } = apiWith(200, {})
    await new PlacesService(api).set(0, hanoi, 'ABCDEFGHIJKLMNOPQRST', 'hanoi')
    expect(sentBody(fetchFn).label).toBe('ABCDEFGHIJKLMNOP')
  })

  test('a long city name used as label is cut to 16 too', async () => {
    const { api, fetchFn } = apiWith(200, {})
    const long: City = { ...hanoi, name: 'Llanfairpwllgwyngyll' }
    await new PlacesService(api).set(0, long, '', 'llanfair')
    expect(sentBody(fetchFn).label).toBe('Llanfairpwllgwyn')
  })

  test('remove sends DELETE', async () => {
    const { api, fetchFn } = apiWith(204)
    await new PlacesService(api).remove(1)
    expect(fetchFn.mock.calls[0][0]).toBe('/api/places/1')
    expect(fetchFn.mock.calls[0][1]?.method).toBe('DELETE')
  })
})

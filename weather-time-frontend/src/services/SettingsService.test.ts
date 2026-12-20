import { describe, expect, test } from 'vitest'
import { SettingsService } from './SettingsService'
import { apiWith } from '../testing/apiWith'

describe('SettingsService', () => {
  test('get reads GET /api/settings', async () => {
    const settings = { id: 1, layout: 1, rotate: 5, poll: 30, places: [] }
    const { api, fetchFn } = apiWith(200, settings)
    await expect(new SettingsService(api).get()).resolves.toEqual(settings)
    expect(fetchFn.mock.calls[0][0]).toBe('/api/settings')
  })

  test('update sends PATCH with numbers, not strings', async () => {
    const { api, fetchFn } = apiWith(200, { id: 1, layout: 2, rotate: 5, poll: 30 })
    await new SettingsService(api).update({ layout: 2, rotate: 5, poll: 30 })
    const [path, init] = fetchFn.mock.calls[0]
    expect(path).toBe('/api/settings')
    expect(init?.method).toBe('PATCH')
    expect(JSON.parse(init?.body as string)).toEqual({ layout: 2, rotate: 5, poll: 30 })
  })
})

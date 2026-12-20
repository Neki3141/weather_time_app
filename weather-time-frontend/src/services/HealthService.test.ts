import { describe, expect, test } from 'vitest'
import { HealthService } from './HealthService'
import { fakeFetch, offlineFetch } from '../testing/fakeFetch'

describe('HealthService', () => {
  test('{ok: true} → up', async () => {
    const fetchFn = fakeFetch(200, { ok: true })
    await expect(new HealthService(fetchFn).check()).resolves.toBe(true)
    expect(fetchFn.mock.calls[0][0]).toBe('/health')
  })

  test('500 → down', async () => {
    await expect(new HealthService(fakeFetch(500, 'boom')).check()).resolves.toBe(false)
  })

  test('server off → down', async () => {
    await expect(new HealthService(offlineFetch()).check()).resolves.toBe(false)
  })
})

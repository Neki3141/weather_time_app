import { describe, expect, test } from 'vitest'
import { LocalTime } from './LocalTime'

describe('LocalTime', () => {
  test('UTC+1 at epoch 0 is 01:00 on Thursday 1 Jan', () => {
    const t = LocalTime.fromUtc(0, 3600)
    expect(t.hhmm()).toBe('01:00')
    expect(t.date()).toBe('THU 01 JAN')
  })

  test('UTC-1 rolls back to the day before', () => {
    const t = LocalTime.fromUtc(0, -3600)
    expect(t.hhmm()).toBe('23:00')
    expect(t.date()).toBe('WED 31 DEC')
  })

  test('hour and minute are padded', () => {
    // 2026-12-09 07:05 UTC = 1796799900
    const t = LocalTime.fromUtc(1796799900, 0)
    expect(t.hour).toBe(7)
    expect(t.minute).toBe(5)
    expect(t.hhmm()).toBe('07:05')
    expect(t.date()).toBe('WED 09 DEC')
  })
})

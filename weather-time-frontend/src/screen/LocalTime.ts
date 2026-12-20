const DAYS = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT']
const MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
const two = (n: number) => String(n).padStart(2, '0')

/**
 * Local date + time of a place, from server UTC seconds + the place's UTC offset.
 * Same idea as the firmware's LocalTime (lib/core/clock/LocalTime).
 */
export class LocalTime {
  readonly hour: number
  readonly minute: number
  private readonly day: number
  private readonly month: number     // 0..11
  private readonly weekday: number   // 0 = Sunday

  private constructor(d: Date) {
    // The Date holds "local time pretending to be UTC", so we read it with getUTC*.
    this.hour = d.getUTCHours()
    this.minute = d.getUTCMinutes()
    this.day = d.getUTCDate()
    this.month = d.getUTCMonth()
    this.weekday = d.getUTCDay()
  }

  static fromUtc(utcSeconds: number, tzSeconds: number): LocalTime {
    return new LocalTime(new Date((utcSeconds + tzSeconds) * 1000))
  }

  /** "07:05" */
  hhmm(): string {
    return `${two(this.hour)}:${two(this.minute)}`
  }

  /** "WED 09 DEC" — like the firmware's formatDate (no year). */
  date(): string {
    return `${DAYS[this.weekday]} ${two(this.day)} ${MONTHS[this.month]}`
  }
}

const dayMonth = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' })
const dayMonthYear = new Intl.DateTimeFormat('en-GB', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  timeZone: 'UTC',
})

/** Parse YYYY-MM-DD as a calendar date (no timezone shift). */
export function parseIsoDate(iso: string): Date | null {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso)
  if (!match) return null
  const date = new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3])))
  return Number.isNaN(date.getTime()) ? null : date
}

/** Days from start to end, both included. Null when either date is missing or end is before start. */
export function countDays(startIso: string, endIso: string): number | null {
  const start = parseIsoDate(startIso)
  const end = parseIsoDate(endIso)
  if (!start || !end) return null
  const days = Math.round((end.getTime() - start.getTime()) / 86_400_000) + 1
  return days >= 1 ? days : null
}

/** "10–17 Dec 2026", "28 Nov – 3 Dec 2026" or "28 Dec 2026 – 3 Jan 2027". */
export function formatDateRange(startIso: string, endIso: string): string {
  const start = parseIsoDate(startIso)
  const end = parseIsoDate(endIso)
  if (!start || !end) return ''
  const sameYear = start.getUTCFullYear() === end.getUTCFullYear()
  const sameMonth = sameYear && start.getUTCMonth() === end.getUTCMonth()
  if (sameMonth) {
    return start.getUTCDate() === end.getUTCDate()
      ? dayMonthYear.format(start)
      : `${start.getUTCDate()}–${dayMonthYear.format(end)}`
  }
  if (sameYear) return `${dayMonth.format(start)} – ${dayMonthYear.format(end)}`
  return `${dayMonthYear.format(start)} – ${dayMonthYear.format(end)}`
}

export function pluralDays(count: number): string {
  return `${count} ${count === 1 ? 'day' : 'days'}`
}

const weekdayDayMonth = new Intl.DateTimeFormat('en-GB', {
  weekday: 'short',
  day: 'numeric',
  month: 'short',
  timeZone: 'UTC',
})

/** "Sat 12 Dec" */
export function formatDayDate(iso: string): string {
  const date = parseIsoDate(iso)
  return date ? weekdayDayMonth.format(date).replace(',', '') : ''
}

/** "12 Dec" */
export function formatDayMonth(iso: string): string {
  const date = parseIsoDate(iso)
  return date ? dayMonth.format(date) : ''
}

/** Today's date (YYYY-MM-DD) in a time zone. */
export function todayIn(timeZone: string): string {
  try {
    return new Intl.DateTimeFormat('en-CA', { timeZone }).format(new Date())
  } catch {
    return new Intl.DateTimeFormat('en-CA').format(new Date())
  }
}

/** The day index for today if the trip is on, else 0 (the first day). */
export function currentDayIndex(startIso: string, endIso: string, timeZone: string): number {
  const today = todayIn(timeZone)
  if (today < startIso || today > endIso) return 0
  return (countDays(startIso, today) ?? 1) - 1
}

export function pluralStops(count: number): string {
  return `${count} ${count === 1 ? 'stop' : 'stops'}`
}

/** "HH:MM" plus minutes, kept inside the day (00:00–23:55). */
export function addMinutes(hhmm: string, minutes: number): string {
  const [h = 0, m = 0] = hhmm.split(':').map(Number)
  const total = Math.min(23 * 60 + 55, Math.max(0, h * 60 + m + minutes))
  return `${String(Math.floor(total / 60)).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`
}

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

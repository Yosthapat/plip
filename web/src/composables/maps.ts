import type { Stop } from '@/types/day'

const ll = (s: Pick<Stop, 'lat' | 'lng'>): string => `${s.lat},${s.lng}`

/** One stop in Google Maps (plan.md, "External services"). No key needed. */
export function stopMapsUrl(stop: Pick<Stop, 'lat' | 'lng' | 'place_url'>): string {
  return stop.place_url || `https://www.google.com/maps/search/?api=1&query=${ll(stop)}`
}

/** The whole day as a transit route, first stop to last. */
export function dayMapsUrl(stops: Pick<Stop, 'lat' | 'lng' | 'place_url'>[]): string | null {
  const first = stops[0]
  const last = stops[stops.length - 1]
  if (!first || !last) return null
  if (stops.length === 1) return stopMapsUrl(first)
  const waypoints = stops.slice(1, -1).map(ll).join('%7C')
  return (
    `https://www.google.com/maps/dir/?api=1&travelmode=transit&origin=${ll(first)}&destination=${ll(last)}` +
    (waypoints ? `&waypoints=${waypoints}` : '')
  )
}

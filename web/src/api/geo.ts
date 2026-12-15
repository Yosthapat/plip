import type { LatLng, Place } from '@/types/geo'
import { request } from './client'

/** `near` puts results around that point first (the trip's base city). */
export function searchPlaces(query: string, signal?: AbortSignal, near?: LatLng | null): Promise<Place[]> {
  const params = new URLSearchParams({ q: query })
  if (near) {
    params.set('near_lat', String(near.lat))
    params.set('near_lng', String(near.lng))
  }
  return request<Place[]>(`/geo/search?${params.toString()}`, { signal })
}

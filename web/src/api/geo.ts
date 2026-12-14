import type { Place } from '@/types/geo'
import { request } from './client'

export function searchPlaces(query: string, signal?: AbortSignal): Promise<Place[]> {
  return request<Place[]>(`/geo/search?q=${encodeURIComponent(query)}`, { signal })
}

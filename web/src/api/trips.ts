import type { JoinPreview, Trip, TripCreate } from '@/types/trip'
import { jsonBody, request } from './client'

export function listTrips(): Promise<Trip[]> {
  return request<Trip[]>('/trips')
}

export function createTrip(body: TripCreate): Promise<Trip> {
  return request<Trip>('/trips', { method: 'POST', ...jsonBody(body) })
}

export function getTrip(tripId: string): Promise<Trip> {
  return request<Trip>(`/trips/${encodeURIComponent(tripId)}`)
}

export function getJoinPreview(inviteCode: string): Promise<JoinPreview> {
  return request<JoinPreview>(`/trips/join/${encodeURIComponent(inviteCode)}`)
}

export function joinTrip(inviteCode: string): Promise<Trip> {
  return request<Trip>(`/trips/join/${encodeURIComponent(inviteCode)}`, { method: 'POST' })
}

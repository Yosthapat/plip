import type {
  DayDetail,
  DaySummary,
  ReactionEmoji,
  ReactionState,
  ReactionTarget,
  ReorderResult,
  StopInput,
} from '@/types/day'
import { jsonBody, request } from './client'

const id = encodeURIComponent

export function listDays(tripId: string): Promise<DaySummary[]> {
  return request<DaySummary[]>(`/trips/${id(tripId)}/days`)
}

export function getDay(dayId: string): Promise<DayDetail> {
  return request<DayDetail>(`/days/${id(dayId)}`)
}

export function renameDay(dayId: string, title: string | null): Promise<DayDetail> {
  return request<DayDetail>(`/days/${id(dayId)}`, { method: 'PATCH', ...jsonBody({ title }) })
}

export function addStop(dayId: string, body: StopInput): Promise<DayDetail> {
  return request<DayDetail>(`/days/${id(dayId)}/stops`, { method: 'POST', ...jsonBody(body) })
}

export function updateStop(stopId: string, body: Partial<StopInput>): Promise<DayDetail> {
  return request<DayDetail>(`/stops/${id(stopId)}`, { method: 'PATCH', ...jsonBody(body) })
}

export function deleteStop(stopId: string): Promise<DayDetail> {
  return request<DayDetail>(`/stops/${id(stopId)}`, { method: 'DELETE' })
}

/** The list stays sorted by time, so the moved stop may come back with a new time. */
export function reorderStops(dayId: string, stopIds: string[], movedStopId: string | null): Promise<ReorderResult> {
  return request<ReorderResult>(`/days/${id(dayId)}/stops/order`, {
    method: 'PUT',
    ...jsonBody({ stop_ids: stopIds, moved_stop_id: movedStopId }),
  })
}

export function setReaction(target_type: ReactionTarget, target_id: string, emoji: ReactionEmoji): Promise<ReactionState> {
  return request<ReactionState>('/reactions', { method: 'PUT', ...jsonBody({ target_type, target_id, emoji }) })
}

export function clearReaction(target_type: ReactionTarget, target_id: string): Promise<ReactionState> {
  return request<ReactionState>('/reactions', { method: 'DELETE', ...jsonBody({ target_type, target_id }) })
}

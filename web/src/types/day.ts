/** Mirrors app/days/handler.py, app/stops/handler.py and app/reactions/handler.py. */
import type { Weather } from './weather'

export type StopCategory = 'sight' | 'food' | 'view' | 'stay' | 'transport'
export type TravelMode = 'walk' | 'ride'
export type ReactionEmoji = 'smile' | 'heart'
export type ReactionTarget = 'stop' | 'photo'

export const STOP_CATEGORIES: readonly StopCategory[] = ['sight', 'food', 'view', 'stay', 'transport']

export const CATEGORY_LABELS: Record<StopCategory, string> = {
  sight: 'Sight',
  food: 'Food',
  view: 'View',
  stay: 'Stay',
  transport: 'Transport',
}

export interface Stop {
  id: string
  position: number
  /** HH:MM */
  time: string
  name: string
  category: StopCategory
  lat: number
  lng: number
  place_url: string | null
  note: string | null
  reaction_count: number
  my_reaction: ReactionEmoji | null
  /** °C at the stop's time; null without a forecast */
  temperature: number | null
}

export interface Gap {
  km: number
  mode: TravelMode
  minutes: number
  label: string
}

export interface DaySummary {
  id: string
  day_index: number
  date: string
  title: string | null
  stop_count: number
  weather: Weather
}

export interface DayDetail {
  id: string
  trip_id: string
  day_index: number
  date: string
  title: string | null
  can_edit: boolean
  /** Sorted by time, then position. */
  stops: Stop[]
  /** gaps[i] is between stops[i] and stops[i + 1]. */
  gaps: Gap[]
  distance_km: number
  distance_label: string
  weather: Weather
}

export interface StopInput {
  time: string
  name: string
  category: StopCategory
  lat: number
  lng: number
  place_url?: string | null
  note?: string | null
}

export interface RetimedStop {
  stop_id: string
  name: string
  time: string
}

export interface ReorderResult {
  day: DayDetail
  retimed: RetimedStop[]
}

export interface ReactionState {
  target_type: ReactionTarget
  target_id: string
  count: number
  my_reaction: ReactionEmoji | null
}

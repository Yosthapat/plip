/** Mirrors app/trips/handler.py. Dates are ISO strings (YYYY-MM-DD). */
export type MemberRole = 'owner' | 'editor' | 'viewer'

export interface Member {
  user_id: string
  display_name: string
  initial: string
  avatar_color: string
  role: MemberRole
}

export interface Trip {
  id: string
  title: string
  country: string
  base_city: string
  base_lat: number
  base_lng: number
  start_date: string
  end_date: string
  timezone: string
  day_count: number
  invite_code: string
  my_role: MemberRole
  members: Member[]
}

export interface TripCreate {
  title: string
  country: string
  base_city: string
  base_lat: number
  base_lng: number
  start_date: string
  end_date: string
}

export interface JoinPreview {
  title: string
  country: string
  base_city: string
  start_date: string
  end_date: string
  day_count: number
  members: Member[]
}

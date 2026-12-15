/** Mirrors app/weather/handler.py. Only `status` is set unless it's "ok". */
export type WeatherStatus = 'ok' | 'too_far' | 'unavailable'
export type WeatherIcon = 'sun' | 'part' | 'cloud' | 'rain'

export interface Weather {
  status: WeatherStatus
  icon: WeatherIcon | null
  label: string | null
  place: string | null
  high: number | null
  low: number | null
  rain_chance: number | null
  /** HH:MM, local to the trip */
  sunset: string | null
}

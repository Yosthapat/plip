/** Mirrors app/geo/handler.py. */
export interface Place {
  name: string
  label: string
  lat: number
  lng: number
  country: string | null
}

export interface LatLng {
  lat: number
  lng: number
}

import { onBeforeUnmount, ref, watch, type Ref } from 'vue'
import { ApiError } from '@/api/client'
import { searchPlaces } from '@/api/geo'
import type { LatLng, Place } from '@/types/geo'

const SEARCH_DEBOUNCE_MS = 400
const MIN_QUERY = 2

/** Debounced place search through the backend (never Nominatim from the browser). */
export function usePlaceSearch(near: () => LatLng | null = () => null): {
  query: Ref<string>
  place: Ref<Place | null>
  results: Ref<Place[]>
  searching: Ref<boolean>
  error: Ref<string | null>
  choose: (next: Place) => void
  preset: (current: Place | null) => void
} {
  const query = ref('')
  const place = ref<Place | null>(null)
  const results = ref<Place[]>([])
  const searching = ref(false)
  const error = ref<string | null>(null)

  let debounce: ReturnType<typeof setTimeout> | undefined
  let inflight: AbortController | null = null

  function stop(): void {
    clearTimeout(debounce)
    inflight?.abort()
    searching.value = false
  }

  watch(query, (text) => {
    if (place.value && text === place.value.name) return
    place.value = null
    stop()
    results.value = []
    error.value = null
    if (text.trim().length < MIN_QUERY) return
    debounce = setTimeout(() => void run(text.trim()), SEARCH_DEBOUNCE_MS)
  })

  async function run(text: string): Promise<void> {
    const controller = new AbortController()
    inflight = controller
    searching.value = true
    try {
      results.value = await searchPlaces(text, controller.signal, near())
    } catch (e) {
      if (e instanceof DOMException && e.name === 'AbortError') return
      error.value = e instanceof ApiError ? e.message : 'Place search failed.'
    } finally {
      if (inflight === controller) searching.value = false
    }
  }

  function choose(next: Place): void {
    place.value = next
    query.value = next.name
    results.value = []
  }

  /** Start from a place that is already chosen (editing), or from nothing. */
  function preset(current: Place | null): void {
    stop()
    place.value = current
    query.value = current?.name ?? ''
    results.value = []
    error.value = null
  }

  onBeforeUnmount(stop)

  return { query, place, results, searching, error, choose, preset }
}

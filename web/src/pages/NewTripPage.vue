<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ApiError } from '@/api/client'
import { createTrip } from '@/api/trips'
import Icon from '@/components/ui/Icon.vue'
import PillButton from '@/components/ui/PillButton.vue'
import PlaceResults from '@/components/ui/PlaceResults.vue'
import { countDays, pluralDays } from '@/composables/format'
import { usePlaceSearch } from '@/composables/usePlaceSearch'
import { useToastStore } from '@/stores/toast'
import type { Place } from '@/types/geo'

const MAX_TRIP_DAYS = 60 // app/trips/const.py

const router = useRouter()
const toast = useToastStore()

const title = ref('')
const country = ref('')
const startDate = ref('')
const endDate = ref('')

const submitError = ref<string | null>(null)
const submitting = ref(false)

const { query: cityQuery, place, results, searching, error: searchError, choose: choosePlace } = usePlaceSearch()

function choose(next: Place): void {
  choosePlace(next)
  if (next.country && !country.value.trim()) country.value = next.country
  if (!title.value.trim()) title.value = next.country ?? next.name
}

const dayCount = computed(() => countDays(startDate.value, endDate.value))
const datesError = computed(() => {
  if (!startDate.value || !endDate.value) return null
  if (dayCount.value === null) return 'The last day must be on or after the first day.'
  if (dayCount.value > MAX_TRIP_DAYS) return `A trip can be at most ${MAX_TRIP_DAYS} days.`
  return null
})
const summary = computed(() => {
  if (datesError.value) return datesError.value
  if (dayCount.value === null) return 'Pick the first and last day'
  return `${pluralDays(dayCount.value)}: Plip makes a plan page for each`
})
const canSubmit = computed(
  () =>
    !submitting.value &&
    title.value.trim() !== '' &&
    country.value.trim() !== '' &&
    place.value !== null &&
    dayCount.value !== null &&
    datesError.value === null,
)

async function submit(): Promise<void> {
  if (!canSubmit.value || !place.value) return
  submitting.value = true
  submitError.value = null
  try {
    const trip = await createTrip({
      title: title.value.trim(),
      country: country.value.trim(),
      base_city: place.value.name,
      base_lat: place.value.lat,
      base_lng: place.value.lng,
      start_date: startDate.value,
      end_date: endDate.value,
    })
    toast.show(`${trip.title} is ready: ${pluralDays(trip.day_count)}`)
    await router.push('/trips')
  } catch (e) {
    submitError.value = e instanceof ApiError ? e.message : "Couldn't create the trip."
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <main class="page">
    <header class="header">
      <p class="eyebrow">Plan a trip</p>
      <RouterLink to="/trips" class="close" aria-label="Close">
        <Icon name="close" :size="18" />
      </RouterLink>
    </header>

    <h1>New trip</h1>

    <form class="form" novalidate @submit.prevent="submit">
      <div class="field">
        <label class="field-label" for="title">Trip name</label>
        <input id="title" v-model="title" class="field-input" type="text" maxlength="120" required />
      </div>

      <div class="field">
        <label class="field-label" for="city">Base city</label>
        <input
          id="city"
          v-model="cityQuery"
          class="field-input"
          type="search"
          autocomplete="off"
          placeholder="Search for a city"
          aria-describedby="city-hint"
          required
        />
        <p id="city-hint" class="field-hint" aria-live="polite">
          <template v-if="place">{{ place.label }}</template>
          <template v-else-if="searching">Searching…</template>
          <template v-else-if="searchError">{{ searchError }}</template>
          <template v-else-if="cityQuery.trim().length >= 2 && !results.length">Pick a place from the list</template>
          <template v-else>Weather and the time zone come from this place</template>
        </p>
        <PlaceResults v-if="results.length" :places="results" @choose="choose" />
      </div>

      <div class="field">
        <label class="field-label" for="country">Country</label>
        <input id="country" v-model="country" class="field-input" type="text" maxlength="80" required />
      </div>

      <div class="dates">
        <div class="field">
          <label class="field-label" for="start">First day</label>
          <input id="start" v-model="startDate" class="field-input date" type="date" required />
        </div>
        <div class="field">
          <label class="field-label" for="end">Last day</label>
          <input id="end" v-model="endDate" class="field-input date" type="date" :min="startDate || undefined" required />
        </div>
      </div>

      <p class="summary" :class="{ invalid: datesError }" role="status">
        <Icon name="calendar" :size="22" />
        <span>{{ summary }}</span>
      </p>

      <p v-if="submitError" class="error-text" role="alert">{{ submitError }}</p>

      <PillButton type="submit" variant="primary" size="lg" block :disabled="!canSubmit">
        {{ submitting ? 'Creating…' : 'Create trip' }}
      </PillButton>
    </form>
  </main>
</template>

<style scoped>
.page {
  display: flex;
  flex-direction: column;
  gap: 18px;
  padding: var(--s5);
}

.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 44px;
}

.header .eyebrow {
  margin: 0;
}

.close {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  border: var(--border);
  border-radius: 50%;
  background: var(--surface);
  color: var(--ink);
}

.form {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.dates {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.date {
  padding: 0 14px;
  font-size: 14px;
}

.summary {
  display: flex;
  align-items: center;
  gap: var(--s3);
  margin: 4px 0 0;
  padding: 14px 18px;
  border-radius: var(--radius-card);
  background: var(--remember);
  font-size: 15px;
  font-weight: 600;
}

.summary.invalid {
  background: var(--cat-food);
}
</style>

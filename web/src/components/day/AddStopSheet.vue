<script setup lang="ts">
import { computed, ref, useId } from 'vue'
import { ApiError } from '@/api/client'
import { addStop, deleteStop, updateStop } from '@/api/days'
import BottomSheet from '@/components/ui/BottomSheet.vue'
import Chip from '@/components/ui/Chip.vue'
import Icon from '@/components/ui/Icon.vue'
import PillButton from '@/components/ui/PillButton.vue'
import PlaceResults from '@/components/ui/PlaceResults.vue'
import { usePlaceSearch } from '@/composables/usePlaceSearch'
import { CATEGORY_LABELS, STOP_CATEGORIES, type DayDetail, type Stop, type StopCategory, type StopInput } from '@/types/day'
import type { LatLng } from '@/types/geo'

/** Add a stop to a day, or edit one (with `stop`). The sheet saves; the parent shows the result. */
const props = defineProps<{
  dayId: string
  dayNumber: number
  stop: Stop | null
  near: LatLng | null
  defaultTime: string
}>()
const emit = defineEmits<{ close: []; saved: [day: DayDetail, message: string] }>()

const ids = { place: useId(), placeHint: useId(), time: useId(), category: useId() }
const editing = computed(() => props.stop !== null)

const { query, place, results, searching, error: searchError, choose, preset } = usePlaceSearch(() => props.near)
preset(props.stop ? { name: props.stop.name, label: props.stop.name, lat: props.stop.lat, lng: props.stop.lng, country: null } : null)

const time = ref(props.stop?.time ?? props.defaultTime)
const category = ref<StopCategory>(props.stop?.category ?? 'sight')
const busy = ref(false)
const error = ref<string | null>(null)
const confirmingDelete = ref(false)

const placeChanged = computed(
  () => !props.stop || !place.value || place.value.lat !== props.stop.lat || place.value.lng !== props.stop.lng || place.value.name !== props.stop.name,
)
const canSave = computed(() => !busy.value && place.value !== null && /^\d{2}:\d{2}$/.test(time.value))
const submitLabel = computed(() => (editing.value ? 'Save' : `Add to Day ${props.dayNumber}`))

async function save(): Promise<void> {
  if (!canSave.value || !place.value) return
  busy.value = true
  error.value = null
  try {
    if (props.stop) {
      const patch: Partial<StopInput> = { time: time.value, category: category.value }
      if (placeChanged.value) {
        Object.assign(patch, { name: place.value.name, lat: place.value.lat, lng: place.value.lng, place_url: null })
      }
      emit('saved', await updateStop(props.stop.id, patch), `Saved ${place.value.name}`)
    } else {
      const body: StopInput = {
        time: time.value,
        name: place.value.name,
        category: category.value,
        lat: place.value.lat,
        lng: place.value.lng,
      }
      emit('saved', await addStop(props.dayId, body), `Added to Day ${props.dayNumber}`)
    }
  } catch (e) {
    error.value = e instanceof ApiError ? e.message : "Couldn't save the stop."
  } finally {
    busy.value = false
  }
}

async function remove(): Promise<void> {
  if (!props.stop || busy.value) return
  if (!confirmingDelete.value) {
    confirmingDelete.value = true
    return
  }
  busy.value = true
  error.value = null
  try {
    emit('saved', await deleteStop(props.stop.id), `Removed ${props.stop.name}`)
  } catch (e) {
    error.value = e instanceof ApiError ? e.message : "Couldn't remove the stop."
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <BottomSheet :title="editing ? 'Edit stop' : 'Add a stop'" @close="emit('close')">
    <form class="form" novalidate @submit.prevent="save">
      <div class="field">
        <label class="field-label" :for="ids.place">Place</label>
        <input
          :id="ids.place"
          v-model="query"
          class="field-input"
          type="search"
          autocomplete="off"
          placeholder="e.g. Chureito Pagoda"
          :aria-describedby="ids.placeHint"
        />
        <p :id="ids.placeHint" class="field-hint" aria-live="polite">
          <template v-if="place && place.label !== place.name">{{ place.label }}</template>
          <template v-else-if="place">Search to pick another place</template>
          <template v-else-if="searching">Searching…</template>
          <template v-else-if="searchError">{{ searchError }}</template>
          <template v-else-if="query.trim().length >= 2 && !results.length">No places found yet</template>
          <template v-else>Search for a place, then pick it from the list</template>
        </p>
        <PlaceResults v-if="results.length" :places="results" @choose="choose" />
      </div>

      <div class="field">
        <label class="field-label" :for="ids.time">Time</label>
        <input :id="ids.time" v-model="time" class="field-input" type="time" step="300" required />
      </div>

      <fieldset class="field categories">
        <legend :id="ids.category" class="field-label">Category</legend>
        <div class="chips">
          <Chip v-for="c in STOP_CATEGORIES" :key="c" :pressed="category === c" @click="category = c">
            <Icon :name="c" :size="16" />
            {{ CATEGORY_LABELS[c] }}
          </Chip>
        </div>
      </fieldset>

      <p v-if="error" class="error-text" role="alert">{{ error }}</p>

      <PillButton type="submit" variant="primary" size="lg" block :disabled="!canSave">
        {{ busy ? 'Saving…' : submitLabel }}
      </PillButton>
      <PillButton v-if="editing" block :disabled="busy" @click="remove">
        {{ confirmingDelete ? 'Tap again to remove it for everyone' : 'Remove stop' }}
      </PillButton>
    </form>
  </BottomSheet>
</template>

<style scoped>
.form {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.categories {
  margin: 0;
  padding: 0;
  border: 0;
}

.categories legend {
  margin-bottom: var(--s2);
  padding: 0;
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: var(--s2);
}
</style>

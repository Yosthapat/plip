<script setup lang="ts">
import { computed, nextTick, ref, useId, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ApiError } from '@/api/client'
import { clearReaction, getDay, listDays, renameDay, reorderStops, setReaction } from '@/api/days'
import { getTrip } from '@/api/trips'
import AddStopSheet from '@/components/day/AddStopSheet.vue'
import DayStrip from '@/components/day/DayStrip.vue'
import StopList from '@/components/day/StopList.vue'
import WeatherCard from '@/components/day/WeatherCard.vue'
import MemberAvatars from '@/components/trip/MemberAvatars.vue'
import Icon from '@/components/ui/Icon.vue'
import LogoMark from '@/components/ui/LogoMark.vue'
import PillButton from '@/components/ui/PillButton.vue'
import { addMinutes, formatDayDate, pluralStops } from '@/composables/format'
import { dayMapsUrl } from '@/composables/maps'
import { useToastStore } from '@/stores/toast'
import type { DayDetail, DaySummary, Stop } from '@/types/day'
import type { Trip } from '@/types/trip'

const FIRST_STOP_TIME = '09:00'
const NEXT_STOP_STEP_MINUTES = 60

const route = useRoute()
const toast = useToastStore()

const tripId = computed(() => String(route.params.tripId))
const dayIndex = computed(() => Number(route.params.dayIndex))

const trip = ref<Trip | null>(null)
const days = ref<DaySummary[]>([])
const day = ref<DayDetail | null>(null)
const error = ref<string | null>(null)
const sheet = ref<{ stop: Stop | null } | null>(null)

function messageFor(e: unknown, fallback: string): string {
  if (e instanceof ApiError) {
    if (e.code === 'not_member') return "You're not on this trip. Ask someone on it for the invite link."
    return e.message
  }
  return fallback
}

watch(
  tripId,
  async (id) => {
    trip.value = null
    days.value = []
    error.value = null
    try {
      const [t, d] = await Promise.all([getTrip(id), listDays(id)])
      trip.value = t
      days.value = d
    } catch (e) {
      error.value = messageFor(e, "Couldn't load this trip.")
    }
  },
  { immediate: true },
)

const summary = computed(() => days.value.find((d) => d.day_index === dayIndex.value) ?? null)

watch(
  () => summary.value?.id,
  async (id) => {
    day.value = null
    if (!id) return
    try {
      const detail = await getDay(id)
      if (summary.value?.id === id) day.value = detail
    } catch (e) {
      error.value = messageFor(e, "Couldn't load this day.")
    }
  },
  { immediate: true },
)

const missingDay = computed(() => trip.value !== null && days.value.length > 0 && summary.value === null)
const canEdit = computed(() => day.value?.can_edit ?? false)
const dayNumber = computed(() => dayIndex.value + 1)
const title = computed(() => day.value?.title || `Day ${dayNumber.value}`)
const eyebrow = computed(() => {
  if (!trip.value || !summary.value) return ''
  return `${trip.value.country} · Day ${dayNumber.value} of ${trip.value.day_count} · ${formatDayDate(summary.value.date)}`
})
const daySummary = computed(() => {
  if (!day.value) return ''
  const count = day.value.stops.length
  if (count === 0) return 'No stops yet'
  return count === 1 ? pluralStops(1) : `${pluralStops(count)} · ${day.value.distance_label}`
})
const mapsUrl = computed(() => (day.value ? dayMapsUrl(day.value.stops) : null))
const near = computed(() => (trip.value ? { lat: trip.value.base_lat, lng: trip.value.base_lng } : null))
const defaultTime = computed(() => {
  const last = day.value?.stops[day.value.stops.length - 1]
  return last ? addMinutes(last.time, NEXT_STOP_STEP_MINUTES) : FIRST_STOP_TIME
})

/** Keep the strip's counts in step with the day we just changed. */
function applyDay(next: DayDetail): void {
  day.value = next
  const cell = days.value.find((d) => d.id === next.id)
  if (cell) {
    cell.stop_count = next.stops.length
    cell.title = next.title
  }
}

async function reload(): Promise<void> {
  if (!summary.value) return
  try {
    applyDay(await getDay(summary.value.id))
  } catch (e) {
    toast.show(messageFor(e, "Couldn't reload the day."))
  }
}

// --- rename -------------------------------------------------------------------

const renaming = ref(false)
const draftTitle = ref('')
const renameInput = ref<HTMLInputElement | null>(null)
const renameButton = ref<HTMLButtonElement | null>(null)
const titleInputId = useId()

async function startRename(): Promise<void> {
  draftTitle.value = day.value?.title ?? ''
  renaming.value = true
  await nextTick()
  renameInput.value?.focus()
}

async function stopRename(): Promise<void> {
  renaming.value = false
  await nextTick()
  renameButton.value?.focus()
}

async function saveRename(): Promise<void> {
  if (!day.value) return
  const next = draftTitle.value.trim()
  if (next === (day.value.title ?? '')) return stopRename()
  try {
    applyDay(await renameDay(day.value.id, next || null))
    await stopRename()
  } catch (e) {
    toast.show(messageFor(e, "Couldn't rename the day."))
  }
}

// --- stops ----------------------------------------------------------------------

function onSaved(next: DayDetail, message: string): void {
  applyDay(next)
  sheet.value = null
  toast.show(message)
}

async function onReorder(stopIds: string[], movedId: string): Promise<void> {
  if (!day.value) return
  try {
    const result = await reorderStops(day.value.id, stopIds, movedId)
    applyDay(result.day)
    const [first, ...rest] = result.retimed
    if (first && rest.length === 0) toast.show(`Moved to ${first.time}`)
    else if (first) toast.show(`${result.retimed.length} times changed to fit the new order`)
  } catch (e) {
    toast.show(messageFor(e, "Couldn't move the stop."))
    await reload()
  }
}

async function onReact(stop: Stop): Promise<void> {
  const target = day.value?.stops.find((s) => s.id === stop.id)
  if (!target) return
  const before = { count: target.reaction_count, mine: target.my_reaction }
  // Optimistic: show the change now, settle on the server's answer.
  target.my_reaction = before.mine ? null : 'smile'
  target.reaction_count = before.count + (before.mine ? -1 : 1)
  try {
    const state = before.mine ? await clearReaction('stop', stop.id) : await setReaction('stop', stop.id, 'smile')
    target.reaction_count = state.count
    target.my_reaction = state.my_reaction
  } catch (e) {
    target.reaction_count = before.count
    target.my_reaction = before.mine
    toast.show(messageFor(e, "Couldn't save your reaction."))
  }
}
</script>

<template>
  <main class="page">
    <header class="header">
      <RouterLink to="/trips" class="home" aria-label="Plip: your trips"><LogoMark /></RouterLink>
      <MemberAvatars v-if="trip" :members="trip.members" />
    </header>

    <p v-if="error" class="error-text" role="alert">{{ error }}</p>
    <template v-else-if="missingDay">
      <p class="muted">This trip has no Day {{ dayNumber }}.</p>
      <PillButton :to="`/trips/${tripId}/days/0`" variant="primary" block>Go to Day 1</PillButton>
    </template>
    <p v-else-if="!trip || !summary" class="muted" role="status">Loading…</p>

    <template v-else>
      <div class="title">
        <p class="eyebrow">{{ eyebrow }}</p>
        <form v-if="renaming" class="rename" @submit.prevent="saveRename">
          <label :for="titleInputId" class="visually-hidden">Name of Day {{ dayNumber }}</label>
          <input
            :id="titleInputId"
            ref="renameInput"
            v-model="draftTitle"
            class="rename-input"
            type="text"
            maxlength="120"
            :placeholder="`Day ${dayNumber}`"
            @keydown.esc.prevent="stopRename"
          />
          <div class="rename-actions">
            <PillButton type="submit" variant="primary">Save</PillButton>
            <PillButton @click="stopRename">Cancel</PillButton>
          </div>
        </form>
        <div v-else class="title-row">
          <h1>{{ title }}</h1>
          <button
            v-if="canEdit"
            ref="renameButton"
            type="button"
            class="pencil"
            :aria-label="`Rename Day ${dayNumber}`"
            @click="startRename"
          >
            <Icon name="pencil" :size="20" />
          </button>
        </div>
        <p class="muted">{{ daySummary }}</p>
      </div>

      <DayStrip :trip-id="tripId" :days="days" :current="dayIndex" />

      <WeatherCard :weather="day?.weather ?? summary.weather" />

      <section class="plan" aria-labelledby="day-plan-heading">
        <div class="plan-head">
          <h2 id="day-plan-heading">Day plan</h2>
          <PillButton v-if="canEdit" variant="primary" icon="plus" @click="sheet = { stop: null }">Add</PillButton>
        </div>

        <p v-if="!day" class="muted" role="status">Loading stops…</p>
        <p v-else-if="day.stops.length === 0" class="muted empty">
          {{ canEdit ? 'Nothing planned yet. Add the first place for this day.' : 'Nothing planned for this day yet.' }}
        </p>
        <StopList
          v-else
          :stops="day.stops"
          :gaps="day.gaps"
          :can-edit="canEdit"
          @edit="sheet = { stop: $event }"
          @react="onReact"
          @reorder="onReorder"
        />
      </section>

      <a v-if="mapsUrl" class="maps-day" :href="mapsUrl" target="_blank" rel="noopener">
        Open the whole day in Google Maps
        <Icon name="external" :size="16" :stroke-width="2" />
      </a>
    </template>

    <AddStopSheet
      v-if="sheet && day"
      :day-id="day.id"
      :day-number="dayNumber"
      :stop="sheet.stop"
      :near="near"
      :default-time="defaultTime"
      @close="sheet = null"
      @saved="onSaved"
    />
  </main>
</template>

<style scoped>
.page {
  display: flex;
  flex-direction: column;
  gap: 18px;
  padding: var(--s5) var(--s5) var(--s8);
  overflow-x: hidden;
}

.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 44px;
}

.home {
  display: inline-flex;
  align-items: center;
  min-height: 44px;
  color: var(--ink);
  text-decoration: none;
}

.title {
  display: flex;
  flex-direction: column;
  gap: var(--s1);
}

.title .eyebrow {
  margin: 0 0 2px;
}

.title-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--s2);
}

.title-row h1 {
  min-width: 0;
  overflow-wrap: anywhere;
}

.pencil {
  display: grid;
  flex: none;
  place-items: center;
  width: 44px;
  height: 44px;
  margin-top: 2px;
  border: var(--border-thin);
  border-radius: 50%;
  background: var(--surface);
}

.rename {
  display: flex;
  flex-direction: column;
  gap: var(--s2);
}

.rename-input {
  width: 100%;
  min-height: 56px;
  padding: 0 var(--s4);
  border: var(--border);
  border-radius: var(--radius-tile);
  background: var(--surface);
  font-family: var(--font-display);
  font-size: 34px;
}

.rename-actions {
  display: flex;
  gap: var(--s2);
}

.muted {
  margin: 0;
  font-size: 13px;
  color: var(--muted);
}

.plan {
  display: flex;
  flex-direction: column;
}

.plan-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 10px;
  border-bottom: var(--border);
}

.plan-head h2 {
  font-size: 30px;
}

.empty {
  padding: var(--s4) 0;
}

.maps-day {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--s2);
  min-height: 50px;
  border: var(--border);
  border-radius: var(--radius-pill);
  background: var(--ink);
  color: var(--bg);
  font-size: 14px;
  font-weight: 600;
  text-decoration: none;
}
</style>

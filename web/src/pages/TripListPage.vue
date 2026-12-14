<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ApiError } from '@/api/client'
import { listTrips } from '@/api/trips'
import MemberAvatars from '@/components/trip/MemberAvatars.vue'
import LogoMark from '@/components/ui/LogoMark.vue'
import PillButton from '@/components/ui/PillButton.vue'
import { currentDayIndex, formatDateRange, pluralDays } from '@/composables/format'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import type { Trip } from '@/types/trip'

const auth = useAuthStore()
const toast = useToastStore()
const router = useRouter()

const trips = ref<Trip[] | null>(null)
const error = ref<string | null>(null)
const menuOpen = ref(false)

onMounted(async () => {
  try {
    trips.value = await listTrips()
  } catch (e) {
    error.value = e instanceof ApiError ? e.message : "Couldn't load your trips."
  }
})

/** Open the trip on today's page while it's on, otherwise on its first day. */
function dayLink(trip: Trip): string {
  return `/trips/${trip.id}/days/${currentDayIndex(trip.start_date, trip.end_date, trip.timezone)}`
}

function inviteUrl(trip: Trip): string {
  return `${window.location.origin}/join/${trip.invite_code}`
}

async function copyInvite(trip: Trip): Promise<void> {
  try {
    await navigator.clipboard.writeText(inviteUrl(trip))
    toast.show('Invite link copied')
  } catch {
    toast.show("Couldn't copy. Long-press the link to copy it.")
  }
}

async function signOut(): Promise<void> {
  menuOpen.value = false
  await auth.signOut()
  await router.replace('/signin')
}
</script>

<template>
  <main class="page">
    <header class="header">
      <LogoMark />
      <div v-if="auth.user" class="account">
        <button
          type="button"
          class="me"
          :aria-label="`Account: ${auth.user.display_name}`"
          :aria-expanded="menuOpen"
          aria-controls="account-menu"
          @click="menuOpen = !menuOpen"
        >
          <span class="me-avatar" :style="{ background: auth.user.avatar_color }" aria-hidden="true">
            {{ auth.user.initial }}
          </span>
        </button>
        <div v-if="menuOpen" id="account-menu" class="menu">
          <p class="menu-email">{{ auth.user.email }}</p>
          <PillButton block @click="signOut">Sign out</PillButton>
        </div>
      </div>
    </header>

    <div class="title">
      <p v-if="trips" class="eyebrow">{{ trips.length }} {{ trips.length === 1 ? 'trip' : 'trips' }}</p>
      <h1>Your trips</h1>
    </div>

    <p v-if="error" class="error-text" role="alert">{{ error }}</p>
    <p v-else-if="!trips" class="muted" role="status">Loading trips…</p>
    <p v-else-if="trips.length === 0" class="muted">No trips yet. Start one, then send the invite link to the people going.</p>

    <ul v-if="trips && trips.length" class="trips">
      <li v-for="trip in trips" :key="trip.id">
        <article class="card" :aria-labelledby="`trip-${trip.id}`">
          <div class="card-top">
            <div class="card-text">
              <p class="eyebrow">{{ trip.country }} · {{ trip.base_city }}</p>
              <h2 :id="`trip-${trip.id}`">
                <RouterLink class="open" :to="dayLink(trip)">{{ trip.title }}</RouterLink>
              </h2>
              <p class="muted">{{ formatDateRange(trip.start_date, trip.end_date) }} · {{ pluralDays(trip.day_count) }}</p>
            </div>
            <MemberAvatars :members="trip.members" ring="surface" />
          </div>
          <PillButton v-if="trip.my_role !== 'viewer'" icon="share" block @click="copyInvite(trip)">
            Copy invite link
          </PillButton>
        </article>
      </li>
    </ul>

    <PillButton to="/trips/new" variant="primary" size="lg" icon="plus" block>New trip</PillButton>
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

.account {
  position: relative;
}

.me {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  padding: 0;
  border: 0;
  background: transparent;
}

.me-avatar {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border-radius: 50%;
  border: var(--border);
  font-size: 13px;
  font-weight: 700;
}

.menu {
  position: absolute;
  right: 0;
  top: 52px;
  z-index: 10;
  display: flex;
  flex-direction: column;
  gap: var(--s3);
  width: 240px;
  padding: var(--s4);
  border: var(--border);
  border-radius: 20px;
  background: var(--surface);
}

.menu-email {
  margin: 0;
  font-size: 13px;
  color: var(--muted);
  overflow-wrap: anywhere;
}

.title {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.muted {
  margin: 0;
  font-size: 13px;
  color: var(--muted);
}

.trips {
  display: flex;
  flex-direction: column;
  gap: var(--s4);
  margin: 0;
  padding: 0;
  list-style: none;
}

.card {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 18px;
  border: var(--border);
  border-radius: var(--radius-card);
  background: var(--surface);
}

.card-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--s3);
}

.card-text {
  display: flex;
  flex-direction: column;
  gap: var(--s1);
  min-width: 0;
}

.card-text .eyebrow,
.card-text p {
  margin: 0;
}

h2 {
  font-size: 30px;
  overflow-wrap: anywhere;
}

/* The whole card opens the trip; the invite button sits above the link. */
.open {
  color: inherit;
  text-decoration: none;
}

.open::after {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: var(--radius-card);
}

.card :deep(button) {
  position: relative;
  z-index: 1;
}
</style>

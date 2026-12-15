<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ApiError } from '@/api/client'
import { getJoinPreview, joinTrip } from '@/api/trips'
import MemberAvatars from '@/components/trip/MemberAvatars.vue'
import Icon from '@/components/ui/Icon.vue'
import LogoMark from '@/components/ui/LogoMark.vue'
import PillButton from '@/components/ui/PillButton.vue'
import { formatDateRange, pluralDays } from '@/composables/format'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import type { JoinPreview } from '@/types/trip'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const toast = useToastStore()

const inviteCode = computed(() => String(route.params.inviteCode ?? ''))
const preview = ref<JoinPreview | null>(null)
const error = ref<string | null>(null)
const joining = ref(false)

const goingLine = computed(() => {
  const names = preview.value?.members.map((m) => m.display_name) ?? []
  if (names.length === 0) return ''
  if (names.length === 1) return `${names[0]} is going`
  if (names.length === 2) return `${names[0]} and ${names[1]} are going`
  return `${names[0]}, ${names[1]} and ${names.length - 2} more are going`
})

onMounted(async () => {
  try {
    const [next] = await Promise.all([getJoinPreview(inviteCode.value), auth.load()])
    preview.value = next
  } catch (e) {
    error.value = e instanceof ApiError ? e.message : "Couldn't open this invite."
  }
})

async function join(): Promise<void> {
  joining.value = true
  error.value = null
  try {
    const trip = await joinTrip(inviteCode.value)
    toast.show(`You're on ${trip.title}`)
    await router.push('/trips')
  } catch (e) {
    error.value = e instanceof ApiError ? e.message : "Couldn't join the trip."
  } finally {
    joining.value = false
  }
}
</script>

<template>
  <main class="page">
    <header class="header">
      <LogoMark />
    </header>

    <p v-if="!preview && !error" class="muted" role="status">Opening invite…</p>
    <p v-if="error" class="error-text" role="alert">{{ error }}</p>

    <template v-if="preview">
      <section class="invite" aria-labelledby="invite-title">
        <p class="eyebrow invite-eyebrow">You're invited to</p>
        <h1 id="invite-title">{{ preview.title }}</h1>
        <p class="invite-meta">
          {{ formatDateRange(preview.start_date, preview.end_date) }} · {{ pluralDays(preview.day_count) }} ·
          {{ preview.base_city }}
        </p>
        <div v-if="preview.members.length" class="going">
          <MemberAvatars :members="preview.members" ring="share" />
          <span>{{ goingLine }}</span>
        </div>
      </section>

      <ul class="features">
        <li>
          <span class="feature-icon plan"><Icon name="calendar" :size="22" /></span>
          <span><strong>Plan</strong><span class="muted">See and edit the stops for each day</span></span>
        </li>
        <li>
          <span class="feature-icon diary"><Icon name="book" :size="22" /></span>
          <span><strong>Diary</strong><span class="muted">Add photos and feelings for the group</span></span>
        </li>
        <li>
          <span class="feature-icon share"><Icon name="share" :size="22" /></span>
          <span><strong>Share</strong><span class="muted">Turn any day into a postcard image</span></span>
        </li>
      </ul>

      <div class="cta">
        <PillButton v-if="auth.user" variant="primary" size="lg" block :disabled="joining" @click="join">
          {{ joining ? 'Joining…' : 'Join trip' }}
        </PillButton>
        <PillButton
          v-else
          variant="primary"
          size="lg"
          block
          :to="{ path: '/signin', query: { next: route.fullPath } }"
        >
          Sign in to join
        </PillButton>
        <p class="muted center">You'll join as an editor and can add stops and photos.</p>
      </div>
    </template>
  </main>
</template>

<style scoped>
.page {
  display: flex;
  flex-direction: column;
  gap: 18px;
  min-height: 100dvh;
  padding: var(--s5);
}

.header {
  display: flex;
  align-items: center;
  min-height: 44px;
}

.muted {
  margin: 0;
  font-size: 13px;
  color: var(--muted);
}

.center {
  text-align: center;
}

.invite {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 18px;
  border-radius: var(--radius-card);
  background: var(--share);
}

.invite-eyebrow {
  margin: 0;
  color: var(--ink);
}

h1 {
  font-size: 48px;
  overflow-wrap: anywhere;
}

.invite-meta {
  margin: 0;
  font-size: 13px;
}

.going {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: var(--s1);
  font-size: 13px;
  font-weight: 600;
}

.features {
  display: flex;
  flex-direction: column;
  margin: 0;
  padding: 0;
  list-style: none;
}

.features li {
  display: flex;
  align-items: center;
  gap: 14px;
  min-height: 60px;
}

.features li + li {
  border-top: 1px solid var(--line);
}

.features li > span:last-child {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.features strong {
  font-size: 15px;
}

.feature-icon {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 44px;
  height: 44px;
  border-radius: var(--radius-tile);
}

.feature-icon.plan {
  background: var(--plan);
}

.feature-icon.diary {
  background: var(--remember);
}

.feature-icon.share {
  background: var(--share);
}

.cta {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: auto;
}
</style>

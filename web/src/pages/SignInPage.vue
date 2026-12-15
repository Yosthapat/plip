<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ApiError } from '@/api/client'
import { devSignIn, signInWithGoogle } from '@/api/auth'
import LogoMark from '@/components/ui/LogoMark.vue'
import PillButton from '@/components/ui/PillButton.vue'
import { useGoogleButton } from '@/composables/useGoogleButton'
import { useAuthStore } from '@/stores/auth'
import type { User } from '@/types/user'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const googleTarget = ref<HTMLElement | null>(null)
const clientId = computed(() => auth.config?.google_client_id ?? null)
const devLogin = computed(() => auth.config?.dev_login ?? false)
const configLoaded = computed(() => auth.config !== null)
const error = ref<string | null>(null)
const busy = ref(false)

const devEmail = ref('you@example.com')
const devName = ref('')

function nextPath(): string {
  const next = route.query.next
  return typeof next === 'string' && next.startsWith('/') && !next.startsWith('//') ? next : '/trips'
}

async function finish(signIn: () => Promise<User>): Promise<void> {
  error.value = null
  busy.value = true
  try {
    auth.setUser(await signIn())
    await router.replace(nextPath())
  } catch (e) {
    error.value = e instanceof ApiError ? e.message : 'Sign-in failed. Try again.'
  } finally {
    busy.value = false
  }
}

const { failed: googleFailed } = useGoogleButton(googleTarget, clientId, (credential) => {
  void finish(() => signInWithGoogle(credential))
})

function submitDev(): void {
  void finish(() => devSignIn(devEmail.value.trim(), devName.value.trim() || null))
}

onMounted(async () => {
  try {
    await auth.loadConfig()
  } catch {
    error.value = "Can't reach the server right now."
  }
})
</script>

<template>
  <main class="page">
    <header class="header">
      <LogoMark />
    </header>

    <section class="hero" aria-labelledby="signin-title">
      <p class="eyebrow">Plan · Diary · Share</p>
      <h1 id="signin-title">Plan the trip.<br /><em>Keep the trip.</em></h1>
      <p class="lede">Day-by-day plans and one shared photo diary for everyone on the trip.</p>

      <div class="actions">
        <div v-if="clientId" ref="googleTarget" class="google" :aria-busy="busy" />
        <p v-if="googleFailed" class="error-text" role="alert">Couldn't load Google sign-in. Check your connection.</p>
        <p v-else-if="clientId" class="note">One tap. Plip only reads your name and email.</p>
        <p v-else-if="configLoaded && !devLogin" class="note">Sign-in isn't set up on this server yet.</p>
        <p v-if="error" class="error-text" role="alert">{{ error }}</p>
      </div>

      <form v-if="devLogin" class="dev" @submit.prevent="submitDev">
        <p class="eyebrow">Dev sign-in (no Google)</p>
        <div class="field">
          <label class="field-label" for="dev-email">Email</label>
          <input id="dev-email" v-model="devEmail" class="field-input" type="email" autocomplete="email" required />
        </div>
        <div class="field">
          <label class="field-label" for="dev-name">Name (new users only)</label>
          <input id="dev-name" v-model="devName" class="field-input" type="text" maxlength="80" />
        </div>
        <PillButton type="submit" block :disabled="busy">Sign in</PillButton>
      </form>
    </section>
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

.hero {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 18px;
  flex-grow: 1;
}

h1 em {
  font-style: italic;
}

.lede {
  margin: 0;
  font-size: 15px;
  line-height: 1.45;
  color: var(--muted);
}

.actions {
  display: flex;
  flex-direction: column;
  gap: var(--s3);
  margin-top: 6px;
}

.google {
  display: flex;
  justify-content: center;
  min-height: 44px;
}

.note {
  margin: 0;
  font-size: 13px;
  line-height: 1.4;
  text-align: center;
  color: var(--muted);
}

.dev {
  display: flex;
  flex-direction: column;
  gap: var(--s3);
  padding: 18px;
  border: var(--border-thin);
  border-radius: 20px;
  background: var(--surface);
}
</style>

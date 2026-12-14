<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { getHealth } from '@/api/health'
import LogoMark from '@/components/ui/LogoMark.vue'

// M1 placeholder: the trip list and create-trip form arrive in M2.
const apiStatus = ref<'checking' | 'ok' | 'down'>('checking')

onMounted(async () => {
  try {
    const health = await getHealth()
    apiStatus.value = health.status === 'ok' ? 'ok' : 'down'
  } catch {
    apiStatus.value = 'down'
  }
})
</script>

<template>
  <main class="page">
    <header class="header">
      <LogoMark />
    </header>

    <p class="eyebrow">Plan · Diary · Share</p>
    <h1>Your trips</h1>

    <p class="status" role="status">
      <span class="dot" :class="apiStatus" aria-hidden="true" />
      <template v-if="apiStatus === 'checking'">Checking the server…</template>
      <template v-else-if="apiStatus === 'ok'">Server is up.</template>
      <template v-else>Can't reach the server right now.</template>
    </p>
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

.status {
  display: inline-flex;
  align-items: center;
  gap: var(--s2);
  margin: 0;
  font-size: 13px;
  color: var(--muted);
}

.dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  border: var(--border-thin);
  background: var(--surface);
}

.dot.ok {
  background: var(--save);
}

.dot.down {
  background: var(--cat-transport);
}
</style>

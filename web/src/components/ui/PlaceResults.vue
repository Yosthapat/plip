<script setup lang="ts">
import type { Place } from '@/types/geo'

defineProps<{ places: Place[] }>()
defineEmits<{ choose: [place: Place] }>()
</script>

<template>
  <ul class="results" aria-label="Places">
    <li v-for="p in places" :key="`${p.lat},${p.lng}`">
      <button type="button" class="result" @click="$emit('choose', p)">
        <span class="result-name">{{ p.name }}</span>
        <span class="result-label">{{ p.label }}</span>
      </button>
    </li>
  </ul>
</template>

<style scoped>
.results {
  display: flex;
  flex-direction: column;
  margin: 0;
  padding: var(--s1) 0;
  list-style: none;
  border: var(--border-thin);
  border-radius: 20px;
  background: var(--surface);
  overflow: hidden;
}

.results li + li {
  border-top: 1px solid var(--line);
}

.result {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  width: 100%;
  min-height: 52px;
  padding: var(--s2) var(--s5);
  border: 0;
  background: transparent;
  text-align: left;
}

.result-name {
  font-size: 15px;
  font-weight: 600;
}

.result-label {
  max-width: 100%;
  overflow: hidden;
  font-size: 12px;
  color: var(--muted);
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>

<script setup lang="ts">
import { nextTick, onMounted, ref, watch } from 'vue'
import { formatDayDate, formatDayMonth, pluralStops } from '@/composables/format'
import type { DaySummary } from '@/types/day'

const props = defineProps<{ tripId: string; days: DaySummary[]; current: number }>()

const strip = ref<HTMLElement | null>(null)

function scrollToCurrent(behavior: ScrollBehavior): void {
  const cell = strip.value?.querySelector<HTMLElement>('[aria-current="page"]')
  cell?.scrollIntoView({ behavior, block: 'nearest', inline: 'center' })
}

onMounted(() => scrollToCurrent('auto'))
watch(
  () => props.current,
  async () => {
    await nextTick()
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    scrollToCurrent(reduce ? 'auto' : 'smooth')
  },
)
</script>

<template>
  <nav ref="strip" class="strip" aria-label="Days">
    <ol>
      <li v-for="d in days" :key="d.id">
        <RouterLink
          :to="`/trips/${tripId}/days/${d.day_index}`"
          class="cell"
          :aria-current="d.day_index === current ? 'page' : undefined"
          :aria-label="`Day ${d.day_index + 1}, ${formatDayDate(d.date)}, ${pluralStops(d.stop_count)}`"
        >
          <span class="label">D{{ d.day_index + 1 }}</span>
          <span class="date">{{ formatDayMonth(d.date) }}</span>
        </RouterLink>
      </li>
    </ol>
  </nav>
</template>

<style scoped>
.strip {
  margin: 0 calc(-1 * var(--s5));
  overflow-x: auto;
  scrollbar-width: none;
}

.strip::-webkit-scrollbar {
  display: none;
}

ol {
  display: flex;
  gap: 6px;
  width: max-content;
  margin: 0;
  padding: 2px var(--s5);
  list-style: none;
}

.cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 3px;
  width: 54px;
  min-height: 86px;
  border: var(--border);
  border-radius: 16px;
  background: var(--surface);
  color: var(--ink);
  text-decoration: none;
}

.cell[aria-current='page'] {
  background: var(--remember);
}

.label {
  font-size: 12px;
  font-weight: 700;
}

.date {
  font-size: 10px;
  color: var(--muted);
}
</style>

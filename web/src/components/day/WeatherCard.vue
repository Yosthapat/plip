<script setup lang="ts">
import Icon from '@/components/ui/Icon.vue'
import type { Weather } from '@/types/weather'

defineProps<{ weather: Weather }>()
</script>

<template>
  <section class="card" aria-label="Weather">
    <template v-if="weather.status === 'ok' && weather.icon">
      <div class="main">
        <Icon :name="weather.icon" :size="40" :stroke-width="1.6" />
        <div>
          <p class="temp">{{ weather.high }}°</p>
          <p class="desc">{{ weather.label }} · {{ weather.place }}</p>
        </div>
      </div>
      <div class="facts">
        <p>H {{ weather.high }}° · L {{ weather.low }}°</p>
        <p v-if="weather.sunset">Sunset {{ weather.sunset }}</p>
        <p v-if="weather.rain_chance !== null">Rain {{ weather.rain_chance }}%</p>
      </div>
    </template>
    <p v-else class="quiet">
      <Icon name="calendar" :size="22" />
      {{ weather.status === 'too_far' ? 'Forecast closer to the date' : 'Weather isn\'t available for this day' }}
    </p>
  </section>
</template>

<style scoped>
.card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--s3);
  padding: 18px;
  border-radius: var(--radius-card);
  background: var(--remember);
}

p {
  margin: 0;
}

.main {
  display: flex;
  align-items: center;
  gap: var(--s3);
}

.temp {
  font-family: var(--font-display);
  font-size: 46px;
  line-height: 1;
}

.desc {
  margin-top: 2px;
  font-size: 13px;
}

.facts {
  font-size: 13px;
  line-height: 1.6;
  text-align: right;
}

.quiet {
  display: flex;
  align-items: center;
  gap: var(--s3);
  font-size: 14px;
  font-weight: 600;
}
</style>

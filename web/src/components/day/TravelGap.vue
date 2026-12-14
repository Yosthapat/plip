<script setup lang="ts">
import Icon from '@/components/ui/Icon.vue'
import type { Gap } from '@/types/day'

defineProps<{ gap: Gap }>()
</script>

<template>
  <p class="gap">
    <Icon name="bus" :size="14" :stroke-width="2" />
    <span>{{ gap.label }}</span>
  </p>
</template>

<style scoped>
.gap {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0;
  min-height: 22px;
  padding: 0 0 0 58px;
  font-size: 12px;
  color: var(--muted);
}
</style>

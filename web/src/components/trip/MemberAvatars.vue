<script setup lang="ts">
import { computed } from 'vue'
import type { Member } from '@/types/trip'

const props = withDefaults(defineProps<{ members: Member[]; max?: number; ring?: 'bg' | 'surface' | 'share' }>(), {
  max: 4,
  ring: 'bg',
})

const shown = computed(() => props.members.slice(0, props.max))
const extra = computed(() => props.members.length - shown.value.length)
const label = computed(() => {
  const names = props.members.map((m) => m.display_name)
  return `${props.members.length} ${props.members.length === 1 ? 'traveler' : 'travelers'}: ${names.join(', ')}`
})
</script>

<template>
  <span class="avatars" :class="`ring-${ring}`" role="img" :aria-label="label">
    <span v-for="m in shown" :key="m.user_id" class="avatar" :style="{ background: m.avatar_color }" aria-hidden="true">
      {{ m.initial }}
    </span>
    <span v-if="extra > 0" class="avatar more" aria-hidden="true">+{{ extra }}</span>
  </span>
</template>

<style scoped>
.avatars {
  display: inline-flex;
  flex-shrink: 0;
}

.avatar {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border-radius: 50%;
  border: var(--border);
  font-size: 13px;
  font-weight: 700;
  color: var(--ink);
}

.avatar + .avatar {
  margin-left: -10px;
}

.more {
  background: var(--surface);
  font-size: 11px;
}

.ring-bg .avatar {
  box-shadow: 0 0 0 2px var(--bg);
}

.ring-surface .avatar {
  box-shadow: 0 0 0 2px var(--surface);
}

.ring-share .avatar {
  box-shadow: 0 0 0 2px var(--share);
}
</style>

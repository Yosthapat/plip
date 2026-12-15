<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, type RouteLocationRaw } from 'vue-router'
import Icon from './Icon.vue'
import type { IconName } from './icons'

const props = withDefaults(
  defineProps<{
    variant?: 'primary' | 'secondary'
    /** Primary actions are 52 px tall; others 44 px. */
    size?: 'md' | 'lg'
    icon?: IconName
    to?: RouteLocationRaw
    type?: 'button' | 'submit'
    disabled?: boolean
    block?: boolean
  }>(),
  { variant: 'secondary', size: 'md', icon: undefined, to: undefined, type: 'button', disabled: false, block: false },
)

const classes = computed(() => ['pill', props.variant, props.size, { block: props.block }])
</script>

<template>
  <RouterLink v-if="to && !disabled" :to="to" :class="classes">
    <Icon v-if="icon" :name="icon" :size="16" />
    <slot />
  </RouterLink>
  <button v-else :type="type" :disabled="disabled" :class="classes">
    <Icon v-if="icon" :name="icon" :size="16" />
    <slot />
  </button>
</template>

<style scoped>
.pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--s2);
  min-height: 44px;
  padding: 0 var(--s5);
  border: var(--border);
  border-radius: var(--radius-pill);
  font-size: 14px;
  font-weight: 600;
  text-decoration: none;
  cursor: pointer;
}

.lg {
  min-height: 52px;
  font-size: 15px;
}

.block {
  display: flex;
  width: 100%;
}

.primary {
  background: var(--ink);
  color: var(--bg);
}

.secondary {
  background: var(--surface);
  color: var(--ink);
}

.pill:disabled {
  cursor: not-allowed;
  background: var(--line);
  color: var(--muted);
  border-color: var(--line);
}
</style>

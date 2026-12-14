<script setup lang="ts">
import { computed } from 'vue'
import { ICON_PATHS, type IconName } from './icons'

const props = withDefaults(
  defineProps<{
    name: IconName
    /** Rendered width and height in px. */
    size?: number
    /** 1.5–2.4 depending on size; defaults to a weight that suits the size. */
    strokeWidth?: number
    /** Set only when the icon carries meaning on its own; otherwise it is hidden from screen readers. */
    label?: string
  }>(),
  { size: 24, strokeWidth: undefined, label: undefined },
)

const stroke = computed(() => props.strokeWidth ?? (props.size <= 16 ? 2.4 : props.size >= 32 ? 1.5 : 2))
</script>

<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    :stroke-width="stroke"
    stroke-linecap="round"
    stroke-linejoin="round"
    :role="label ? 'img' : undefined"
    :aria-label="label"
    :aria-hidden="label ? undefined : 'true'"
    focusable="false"
  >
    <path :d="ICON_PATHS[name]" />
  </svg>
</template>

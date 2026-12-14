<script setup lang="ts">
withDefaults(defineProps<{ pressed?: boolean; excluded?: boolean }>(), { pressed: false, excluded: false })
defineEmits<{ click: [] }>()
</script>

<template>
  <button type="button" class="chip" :class="{ pressed, excluded }" :aria-pressed="pressed" @click="$emit('click')">
    <slot />
  </button>
</template>

<style scoped>
.chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 44px;
  padding: 0 var(--s4);
  border: var(--border);
  border-radius: var(--radius-pill);
  background: var(--surface);
  color: var(--ink);
  font-size: 13px;
  font-weight: 600;
}

.pressed {
  background: var(--ink);
  color: var(--bg);
}

.excluded {
  color: var(--muted);
  text-decoration: line-through;
}
</style>

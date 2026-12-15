<script setup lang="ts">
import Icon from './Icon.vue'
</script>

<template>
  <span class="brand">
    <span class="mark"><Icon name="logo" :size="15" :stroke-width="2.4" /></span>
    <span class="name">Plip</span>
  </span>
</template>

<style scoped>
.brand {
  display: inline-flex;
  align-items: center;
  gap: var(--s2);
}

.mark {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: var(--plan);
  border: var(--border);
  color: var(--ink);
}

.name {
  font-family: var(--font-display);
  font-size: 26px;
  line-height: 1;
}
</style>

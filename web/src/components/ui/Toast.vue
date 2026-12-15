<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { useToastStore } from '@/stores/toast'

const { message } = storeToRefs(useToastStore())
</script>

<template>
  <div class="toast-region" role="status" aria-live="polite">
    <p v-if="message" class="toast">{{ message }}</p>
  </div>
</template>

<style scoped>
.toast-region {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 104px;
  display: flex;
  justify-content: center;
  pointer-events: none;
  z-index: 50;
}

.toast {
  margin: 0;
  padding: var(--s3) 18px;
  border-radius: var(--radius-pill);
  background: var(--ink);
  color: var(--bg);
  font-size: 13px;
  font-weight: 600;
}
</style>

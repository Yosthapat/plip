<script setup lang="ts">
import { RouterView } from 'vue-router'
import Toast from '@/components/ui/Toast.vue'
</script>

<template>
  <div class="app-column">
    <RouterView />
  </div>
  <Toast />
</template>

import { createRouter, createWebHistory } from 'vue-router'
import TripListPage from '@/pages/TripListPage.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/trips' },
    { path: '/trips', name: 'trips', component: TripListPage },
  ],
})

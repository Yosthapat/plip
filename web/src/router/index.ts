import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import DayPlanPage from '@/pages/DayPlanPage.vue'
import JoinPage from '@/pages/JoinPage.vue'
import NewTripPage from '@/pages/NewTripPage.vue'
import SignInPage from '@/pages/SignInPage.vue'
import TripListPage from '@/pages/TripListPage.vue'

declare module 'vue-router' {
  interface RouteMeta {
    /** Signed-out visitors go to /signin and come back afterwards. */
    requiresAuth?: boolean
    /** Signed-in visitors skip this page. */
    guestOnly?: boolean
  }
}

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/trips' },
    { path: '/signin', name: 'signin', component: SignInPage, meta: { guestOnly: true } },
    { path: '/trips', name: 'trips', component: TripListPage, meta: { requiresAuth: true } },
    { path: '/trips/new', name: 'new-trip', component: NewTripPage, meta: { requiresAuth: true } },
    { path: '/trips/:tripId', redirect: (to) => `/trips/${String(to.params.tripId)}/days/0` },
    {
      path: '/trips/:tripId/days/:dayIndex(\\d+)',
      name: 'day',
      component: DayPlanPage,
      meta: { requiresAuth: true },
    },
    { path: '/join/:inviteCode', name: 'join', component: JoinPage },
    { path: '/:pathMatch(.*)*', redirect: '/trips' },
  ],
})

router.beforeEach(async (to) => {
  if (!to.meta.requiresAuth && !to.meta.guestOnly) return true
  const auth = useAuthStore()
  let user = null
  try {
    user = await auth.load()
  } catch {
    // Server unreachable: let the page show its own error.
    return true
  }
  if (to.meta.requiresAuth && !user) return { path: '/signin', query: { next: to.fullPath } }
  if (to.meta.guestOnly && user) return '/trips'
  return true
})

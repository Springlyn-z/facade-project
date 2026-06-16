/**
 * Vue Router -- route definitions and navigation guards.
 */

import { createRouter, createWebHashHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import LoginView from '../views/LoginView.vue'
import GenerateView from '../views/GenerateView.vue'

const routes = [
  {
    path: '/',
    redirect: '/generate',
  },
  {
    path: '/login',
    name: 'Login',
    component: LoginView,
    meta: { requiresAuth: false },
  },
  {
    path: '/generate',
    name: 'Generate',
    component: GenerateView,
    meta: { requiresAuth: true },
  },
]

const router = createRouter({
  history: createWebHashHistory(),
  routes,
})

/* ── Navigation Guard ───────────────────────────────────────── */

router.beforeEach((to, _from, next) => {
  const auth = useAuthStore()

  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    // Not logged in -> redirect to login page
    next({ name: 'Login', query: { redirect: to.fullPath } })
  } else if (to.name === 'Login' && auth.isLoggedIn) {
    // Already logged in -> redirect to generate page
    next({ name: 'Generate' })
  } else {
    next()
  }
})

export default router

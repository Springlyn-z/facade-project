<script setup lang="ts">
/**
 * Root application component -- navigation bar + router view.
 */

import { onMounted } from 'vue'
import { useAuthStore } from './stores/auth'
import AppNav from './components/AppNav.vue'

const auth = useAuthStore()

// If a token already exists on startup, try to fetch user info
onMounted(() => {
  if (auth.isLoggedIn) {
    auth.fetchUser()
  }
})
</script>

<template>
  <AppNav />
  <router-view />
</template>

/**
 * Pinia Auth Store
 *
 * Manages JWT token and current user info retrieval/clearance.
 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import http from '../api'

/* ── Types ────────────────────────────────────────────────── */

export interface UserInfo {
  id: number
  username: string
  email: string
  created_at: string
}

interface LoginBody {
  username: string
  password: string
}

interface RegisterBody {
  username: string
  email: string
  password: string
}

interface TokenResponse {
  access_token: string
  token_type: string
}

/* ── Store ────────────────────────────────────────────────── */

export const useAuthStore = defineStore('auth', () => {
  /* ---- state ---- */
  const token = ref<string | null>(localStorage.getItem('token'))
  const user = ref<UserInfo | null>(null)
  const loading = ref(false)

  /* ---- getters ---- */
  const isLoggedIn = computed(() => !!token.value)

  /* ---- actions ---- */

  /** Login -> save token */
  async function login(body: LoginBody) {
    loading.value = true
    try {
      const { data } = await http.post<TokenResponse>('/api/auth/login', body)
      token.value = data.access_token
      localStorage.setItem('token', data.access_token)
      await fetchUser()
    } finally {
      loading.value = false
    }
  }

  /** Register (does not auto-login; the page controls the next step) */
  async function register(body: RegisterBody) {
    const { data } = await http.post<UserInfo>('/api/auth/register', body)
    return data
  }

  /** Fetch current user info */
  async function fetchUser() {
    if (!token.value) return
    try {
      const { data } = await http.get<UserInfo>('/api/auth/me')
      user.value = data
    } catch {
      // Token expired -> clear
      logout()
    }
  }

  /** Logout */
  function logout() {
    token.value = null
    user.value = null
    localStorage.removeItem('token')
  }

  return {
    token,
    user,
    loading,
    isLoggedIn,
    login,
    register,
    fetchUser,
    logout,
  }
})

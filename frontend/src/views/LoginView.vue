<script setup lang="ts">
/**
 * Login / Register page
 *
 * Uses tabs to switch between login and register forms.
 * On successful login, redirects to the generate page.
 */

import { ref, reactive } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

/* ── Form Mode ────────────────────────────────────────────── */

const mode = ref<'login' | 'register'>('login')
const errorMsg = ref<string | null>(null)
const submitting = ref(false)

function switchMode(m: 'login' | 'register') {
  mode.value = m
  errorMsg.value = null
}

/* ── Login Form ───────────────────────────────────────────── */

const loginForm = reactive({
  username: '',
  password: '',
})

async function handleLogin() {
  if (!loginForm.username || !loginForm.password) {
    errorMsg.value = '请输入用户名和密码'
    return
  }
  submitting.value = true
  errorMsg.value = null
  try {
    await auth.login({
      username: loginForm.username,
      password: loginForm.password,
    })
    // Redirect to the previous page or the generate page
    const redirect = (route.query.redirect as string) || '/generate'
    router.push(redirect)
  } catch (err: unknown) {
    if (err && typeof err === 'object' && 'response' in err) {
      const axiosErr = err as { response?: { data?: { detail?: string } } }
      errorMsg.value = axiosErr.response?.data?.detail || '登录失败，请重试'
    } else {
      errorMsg.value = '连接失败，后端服务是否已启动？'
    }
  } finally {
    submitting.value = false
  }
}

/* ── Register Form ────────────────────────────────────────── */

const registerForm = reactive({
  username: '',
  email: '',
  password: '',
  confirmPassword: '',
})

async function handleRegister() {
  const { username, email, password, confirmPassword } = registerForm
  if (!username || !email || !password) {
    errorMsg.value = '请填写所有字段'
    return
  }
  if (password !== confirmPassword) {
    errorMsg.value = '两次密码不一致'
    return
  }
  if (password.length < 6) {
    errorMsg.value = '密码至少需要6个字符'
    return
  }

  submitting.value = true
  errorMsg.value = null
  try {
    await auth.register({ username, email, password })
    // Registration successful -> switch to login mode and pre-fill username
    loginForm.username = username
    loginForm.password = ''
    mode.value = 'login'
    errorMsg.value = null
  } catch (err: unknown) {
    if (err && typeof err === 'object' && 'response' in err) {
      const axiosErr = err as { response?: { data?: { detail?: string } } }
      errorMsg.value = axiosErr.response?.data?.detail || '注册失败，请重试'
    } else {
      errorMsg.value = '连接失败，后端服务是否已启动？'
    }
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-card">
      <!-- Header -->
      <div class="auth-header">
        <h1 class="auth-logo">立面图生成器</h1>
        <p class="auth-desc">语义分割图 → 建筑立面图</p>
      </div>

      <!-- Tab Switcher -->
      <div class="auth-tabs">
        <button
          class="tab"
          :class="{ active: mode === 'login' }"
          @click="switchMode('login')"
        >
          登录
        </button>
        <button
          class="tab"
          :class="{ active: mode === 'register' }"
          @click="switchMode('register')"
        >
          注册
        </button>
      </div>

      <!-- Login Form -->
      <form v-if="mode === 'login'" class="auth-form" @submit.prevent="handleLogin">
        <div class="field">
          <label for="login-username">用户名</label>
          <input
            id="login-username"
            v-model.trim="loginForm.username"
            type="text"
            placeholder="请输入用户名"
            autocomplete="username"
            required
          />
        </div>
        <div class="field">
          <label for="login-password">密码</label>
          <input
            id="login-password"
            v-model="loginForm.password"
            type="password"
            placeholder="请输入密码"
            autocomplete="current-password"
            required
          />
        </div>

        <button type="submit" class="btn btn-primary btn-full" :disabled="submitting">
          <span v-if="submitting" class="spinner-mini" />
          {{ submitting ? '登录中...' : '登录' }}
        </button>
      </form>

      <!-- Register Form -->
      <form v-else class="auth-form" @submit.prevent="handleRegister">
        <div class="field">
          <label for="reg-username">用户名</label>
          <input
            id="reg-username"
            v-model.trim="registerForm.username"
            type="text"
            placeholder="3~50个字符"
            autocomplete="username"
            required
          />
        </div>
        <div class="field">
          <label for="reg-email">邮箱</label>
          <input
            id="reg-email"
            v-model.trim="registerForm.email"
            type="email"
            placeholder="example@mail.com"
            autocomplete="email"
            required
          />
        </div>
        <div class="field">
          <label for="reg-password">密码</label>
          <input
            id="reg-password"
            v-model="registerForm.password"
            type="password"
            placeholder="至少6个字符"
            autocomplete="new-password"
            required
          />
        </div>
        <div class="field">
          <label for="reg-confirm">确认密码</label>
          <input
            id="reg-confirm"
            v-model="registerForm.confirmPassword"
            type="password"
            placeholder="再次输入密码"
            autocomplete="new-password"
            required
          />
        </div>

        <button type="submit" class="btn btn-primary btn-full" :disabled="submitting">
          <span v-if="submitting" class="spinner-mini" />
          {{ submitting ? '注册中...' : '注册' }}
        </button>
      </form>

      <!-- Error Message -->
      <div v-if="errorMsg" class="auth-error">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="error-icon">
          <circle cx="12" cy="12" r="10" />
          <path d="M12 8v4m0 4h.01" stroke-linecap="round" />
        </svg>
        {{ errorMsg }}
      </div>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: calc(100vh - 80px);
  padding: 24px;
}

.auth-card {
  width: 100%;
  max-width: 400px;
  background: var(--surface);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
  padding: 36px 32px 28px;
}

.auth-header {
  text-align: center;
  margin-bottom: 24px;
}

.auth-logo {
  font-size: 26px;
  font-weight: 700;
  letter-spacing: -0.5px;
  background: linear-gradient(135deg, var(--primary), #a855f7);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  margin-bottom: 4px;
}

.auth-desc {
  font-size: 14px;
  color: var(--text-secondary);
}

/* ── Tabs ─────────────────────── */

.auth-tabs {
  display: flex;
  gap: 0;
  margin-bottom: 24px;
  border-radius: var(--radius-sm);
  background: var(--bg);
  padding: 3px;
}

.tab {
  flex: 1;
  padding: 8px 0;
  font-size: 14px;
  font-weight: 600;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  background: transparent;
  color: var(--text-secondary);
  transition: all 0.15s;
}

.tab.active {
  background: var(--surface);
  color: var(--text);
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}

/* ── Form ─────────────────────── */

.auth-form {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.field label {
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
}

.field input {
  padding: 10px 12px;
  font-size: 14px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--bg);
  color: var(--text);
  outline: none;
  transition: border-color 0.15s;
}

.field input:focus {
  border-color: var(--primary);
  background: var(--surface);
  box-shadow: 0 0 0 3px var(--primary-light);
}

.field input::placeholder {
  color: #94a3b8;
}

.btn-full {
  width: 100%;
  justify-content: center;
  margin-top: 4px;
}

/* ── Error ────────────────────── */

.auth-error {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 16px;
  padding: 10px 14px;
  background: var(--error-bg);
  border: 1px solid #fecaca;
  border-radius: var(--radius-sm);
  color: var(--error);
  font-size: 13px;
}

.error-icon {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
}

/* ── Spinner mini ─────────────── */

.spinner-mini {
  width: 16px;
  height: 16px;
  border: 2px solid rgba(255, 255, 255, 0.4);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}
</style>

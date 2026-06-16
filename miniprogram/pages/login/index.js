/**
 * Login / Register page.
 */
const { request } = require('../../utils/request')

const app = getApp()

Page({
  data: {
    activeTab: 'login', // 'login' | 'register'

    loginForm: { username: '', password: '' },
    registerForm: { username: '', email: '', password: '' },

    loading: false,
    error: '',
  },

  // ── Redirect to home if already logged in ────────────────
  onShow() {
    const token = wx.getStorageSync('token')
    if (token) {
      wx.switchTab({ url: '/pages/index/index' })
    }
  },

  // ── Switch Tab ────────────────────────────────────────────
  switchTab(e) {
    const tab = e.currentTarget.dataset.tab
    this.setData({ activeTab: tab, error: '' })
  },

  // ── Form Input ────────────────────────────────────────────
  onInput(e) {
    const { field, form } = e.currentTarget.dataset
    if (form === 'login') {
      this.setData({ [`loginForm.${field}`]: e.detail.value })
    } else {
      this.setData({ [`registerForm.${field}`]: e.detail.value })
    }
  },

  // ── Login ─────────────────────────────────────────────────
  handleLogin() {
    const { username, password } = this.data.loginForm
    if (!username.trim()) return this._showError('请输入用户名')
    if (!password.trim()) return this._showError('请输入密码')

    this.setData({ loading: true, error: '' })

    request({
      url: '/auth/login',
      method: 'POST',
      data: { username: username.trim(), password },
    })
      .then((res) => {
        const { access_token } = res.data
        // Save token
        app.setToken(access_token)
        // Fetch user info
        return request({ url: '/auth/me' })
      })
      .then((res) => {
        app.setUserInfo(res.data)
        wx.switchTab({ url: '/pages/index/index' })
      })
      .catch((err) => {
        const msg = err.message || '登录失败'
        this._showError(msg)
      })
      .finally(() => {
        this.setData({ loading: false })
      })
  },

  // ── Register ──────────────────────────────────────────────
  handleRegister() {
    const { username, email, password } = this.data.registerForm
    if (!username.trim()) return this._showError('请输入用户名')
    if (!email.trim()) return this._showError('请输入邮箱')
    if (!password.trim()) return this._showError('请输入密码')

    this.setData({ loading: true, error: '' })

    request({
      url: '/auth/register',
      method: 'POST',
      data: { username: username.trim(), email: email.trim(), password },
    })
      .then(() => {
        wx.showToast({ title: '注册成功，请登录', icon: 'success' })
        // Switch to login tab, pre-fill username
        this.setData({
          activeTab: 'login',
          'loginForm.username': username.trim(),
          error: '',
        })
      })
      .catch((err) => {
        const msg = err.message || '注册失败'
        this._showError(msg)
      })
      .finally(() => {
        this.setData({ loading: false })
      })
  },

  _showError(msg) {
    // Try to extract detail from response body
    let text = msg
    try {
      const parsed = JSON.parse(msg)
      if (parsed.detail) text = parsed.detail
    } catch (_) {
      // Already plain text
    }
    this.setData({ error: text })
  },
})

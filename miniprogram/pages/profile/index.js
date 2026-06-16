/**
 * Profile page -- user info display & logout.
 */
const { request } = require('../../utils/request')
const app = getApp()

Page({
  data: {
    userInfo: null,
    loading: true,
  },

  onShow() {
    this._loadUserInfo()
  },

  _loadUserInfo() {
    // Prefer local cache
    const local = app.globalData.userInfo || wx.getStorageSync('userInfo')
    if (local) {
      this.setData({ userInfo: local, loading: false })
    }

    // Refresh from server
    request({ url: '/auth/me' })
      .then((res) => {
        const info = res.data
        app.setUserInfo(info)
        this.setData({ userInfo: info, loading: false })
      })
      .catch(() => {
        this.setData({ loading: false })
      })
  },

  handleLogout() {
    wx.showModal({
      title: '确认退出',
      content: '确定要退出登录吗？',
      success: (res) => {
        if (res.confirm) {
          app.clearAuth()
          wx.reLaunch({ url: '/pages/login/index' })
        }
      },
    })
  },
})

/**
 * Wrapper for wx.request / wx.uploadFile -- automatically attaches Bearer Token.
 *
 * - Non-401 errors are rejected directly.
 * - 401 -> clears token and redirects to login.
 *
 * predictUpload is used for the /predict endpoint (returns binary image),
 * using wx.request with manually constructed multipart/form-data and responseType: arraybuffer.
 */
const { getBaseUrl } = require('../config')

// ── Generic JSON Request ────────────────────────────────────

function request(options) {
  const token = wx.getStorageSync('token')

  return new Promise((resolve, reject) => {
    wx.request({
      url: getBaseUrl() + options.url,
      method: options.method || 'GET',
      data: options.data,
      header: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...options.header,
      },
      responseType: options.responseType || 'text',
      success(res) {
        if (res.statusCode === 401) {
          _clearAndRedirect()
          reject(new Error('Not logged in or token expired'))
          return
        }
        if (res.statusCode >= 400) {
          // Try to extract backend error detail
          const detail = res.data && res.data.detail ? res.data.detail : `Request failed (${res.statusCode})`
          reject(new Error(detail))
          return
        }
        resolve(res)
      },
      fail(err) {
        reject(new Error(`Network request failed: ${err.errMsg || JSON.stringify(err)}`))
      },
    })
  })
}

// ── Upload Image and Generate Facade (returns binary) ──────

function predictUpload(filePath) {
  return new Promise((resolve, reject) => {
    const token = wx.getStorageSync('token')
    if (!token) {
      _clearAndRedirect()
      reject(new Error('Not logged in'))
      return
    }

    let fileData
    try {
      fileData = wx.getFileSystemManager().readFileSync(filePath)
    } catch (e) {
      reject(new Error('Failed to read file'))
      return
    }

    // Construct multipart/form-data boundary
    const boundary = '----Boundary' + Math.random().toString(36).slice(2)
    const fileName = 'image.png'

    const headerStr =
      '--' + boundary + '\r\n' +
      'Content-Disposition: form-data; name="file"; filename="' + fileName + '"\r\n' +
      'Content-Type: image/png\r\n\r\n'
    const footerStr = '\r\n--' + boundary + '--\r\n'

    const headerBuf = _str2ab(headerStr)
    const footerBuf = _str2ab(footerStr)

    // Concatenate the full request body ArrayBuffer
    const totalLen = headerBuf.byteLength + fileData.byteLength + footerBuf.byteLength
    const combined = new Uint8Array(totalLen)
    combined.set(new Uint8Array(headerBuf), 0)
    combined.set(new Uint8Array(fileData), headerBuf.byteLength)
    combined.set(new Uint8Array(footerBuf), headerBuf.byteLength + fileData.byteLength)

    wx.request({
      url: getBaseUrl() + '/predict',
      method: 'POST',
      data: combined.buffer,
      header: {
        'Content-Type': 'multipart/form-data; boundary=' + boundary,
        Authorization: 'Bearer ' + token,
      },
      responseType: 'arraybuffer',
      success(res) {
        if (res.statusCode === 200) {
          resolve(res.data) // ArrayBuffer
        } else if (res.statusCode === 401) {
          _clearAndRedirect()
          reject(new Error('Not logged in or token expired'))
        } else {
          // Try to decode error
          const text = _ab2str(res.data)
          try {
            const errJson = JSON.parse(text)
            reject(new Error(errJson.detail || 'Server error (' + res.statusCode + ')'))
          } catch {
            reject(new Error('Server error (' + res.statusCode + ')'))
          }
        }
      },
      fail() {
        reject(new Error('Network request failed. Is the backend running?'))
      },
    })
  })
}

// ── Helpers ─────────────────────────────────────────────────

function _str2ab(str) {
  const buf = new ArrayBuffer(str.length)
  const view = new Uint8Array(buf)
  for (let i = 0; i < str.length; i++) {
    view[i] = str.charCodeAt(i)
  }
  return buf
}

function _ab2str(ab) {
  const view = new Uint8Array(ab)
  let s = ''
  for (let i = 0; i < view.length; i++) {
    s += String.fromCharCode(view[i])
  }
  return s
}

function _clearAndRedirect() {
  wx.removeStorageSync('token')
  wx.removeStorageSync('userInfo')
  wx.redirectTo({ url: '/pages/login/index' })
}

module.exports = { request, predictUpload, getBaseUrl }

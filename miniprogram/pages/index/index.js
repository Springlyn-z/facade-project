/**
 * Home page -- Facade generation.
 * Select a semantic segmentation map -> upload to backend -> preview the generated facade -> save to album.
 */
const { predictUpload } = require('../../utils/request')

Page({
  data: {
    tempFilePath: '',   // Temporary path of the selected image
    resultImage: '',    // Local temporary path of the generated result
    uploading: false,   // Upload / generation in progress
    stage: '',          // '' | 'uploading' | 'generating' | 'done'
    error: '',
  },

  // ── Select Image ──────────────────────────────────────────
  chooseImage() {
    if (this.data.uploading) return

    wx.chooseMedia({
      count: 1,
      mediaType: ['image'],
      sourceType: ['album', 'camera'],
      success: (res) => {
        this.setData({
          tempFilePath: res.tempFiles[0].tempFilePath,
          resultImage: '',
          stage: '',
          error: '',
        })
      },
      fail: (err) => {
        // Ignore if user cancelled the selection
        if (err.errMsg && err.errMsg.indexOf('cancel') === -1) {
          this.setData({ error: '选择图片失败：' + err.errMsg })
        }
      },
    })
  },

  // ── Generate Facade ───────────────────────────────────────
  generate() {
    if (!this.data.tempFilePath) return

    this.setData({ uploading: true, stage: 'uploading', error: '' })

    // Upload + inference (backend processes synchronously)
    predictUpload(this.data.tempFilePath)
      .then((arrayBuffer) => {
        this.setData({ stage: 'generating' })

        // Write the returned binary to a temporary file
        const fs = wx.getFileSystemManager()
        const savePath = wx.env.USER_DATA_PATH + '/facade_result_' + Date.now() + '.png'

        return new Promise((resolveSave, rejectSave) => {
          fs.writeFile({
            filePath: savePath,
            data: arrayBuffer,
            success() {
              resolveSave(savePath)
            },
            fail(err) {
              rejectSave(new Error('保存结果失败：' + err.errMsg))
            },
          })
        })
      })
      .then((savePath) => {
        this.setData({
          resultImage: savePath,
          uploading: false,
          stage: 'done',
        })
      })
      .catch((err) => {
        this.setData({
          error: err.message || '生成失败',
          uploading: false,
          stage: '',
        })
      })
  },

  // ── Save to Album ─────────────────────────────────────────
  saveToAlbum() {
    if (!this.data.resultImage) return

    wx.getSetting({
      success: (res) => {
        if (res.authSetting['scope.writePhotosAlbum']) {
          this._doSaveImage()
        } else {
          wx.authorize({
            scope: 'scope.writePhotosAlbum',
            success: () => this._doSaveImage(),
            fail: () => {
              wx.showModal({
                title: '需要权限',
                content: '保存图片需要相册写入权限，是否前往设置？',
                success: (modalRes) => {
                  if (modalRes.confirm) wx.openSetting()
                },
              })
            },
          })
        }
      },
    })
  },

  _doSaveImage() {
    wx.saveImageToPhotosAlbum({
      filePath: this.data.resultImage,
      success() {
        wx.showToast({ title: '已保存到相册', icon: 'success' })
      },
      fail(err) {
        wx.showToast({
          title: '保存失败：' + (err.errMsg || '未知错误'),
          icon: 'none',
        })
      },
    })
  },

  // ── View Large Image ──────────────────────────────────────
  previewImage() {
    if (!this.data.resultImage) return
    wx.previewImage({
      urls: [this.data.resultImage],
    })
  },

  // ── Reset ─────────────────────────────────────────────────
  reset() {
    this.setData({
      tempFilePath: '',
      resultImage: '',
      uploading: false,
      stage: '',
      error: '',
    })
  },
})

<script setup lang="ts">
/**
 * Facade generation page (auth required).
 *
 * Upload a semantic segmentation map -> call /predict -> display the generated facade.
 * Supports drag-and-drop upload, preview, download, and zoom.
 */

import { ref } from 'vue'
import http from '../api'

const fileInput = ref<HTMLInputElement | null>(null)
const selectedFile = ref<File | null>(null)
const previewUrl = ref<string | null>(null)
const generatedUrl = ref<string | null>(null)
const loading = ref(false)
const errorMsg = ref<string | null>(null)
const modalSrc = ref<string | null>(null)
const dragOver = ref(false)

function onFileSelect(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (file) handleFile(file)
}

function onDrop(e: DragEvent) {
  e.preventDefault()
  dragOver.value = false
  const file = e.dataTransfer?.files?.[0]
  if (file?.type.startsWith('image/')) {
    handleFile(file)
  }
}

function handleFile(file: File) {
  cleanupUrls()
  selectedFile.value = file
  previewUrl.value = URL.createObjectURL(file)
  generatedUrl.value = null
  errorMsg.value = null
}

function cleanupUrls() {
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
  if (generatedUrl.value) URL.revokeObjectURL(generatedUrl.value)
}

async function generate() {
  if (!selectedFile.value) return
  loading.value = true
  errorMsg.value = null

  try {
    const form = new FormData()
    form.append('file', selectedFile.value)
    const res = await http.post('/api/predict', form, {
      responseType: 'blob',
      //headers: { 'Content-Type': 'multipart/form-data' },
    })
    if (generatedUrl.value) URL.revokeObjectURL(generatedUrl.value)
    generatedUrl.value = URL.createObjectURL(new Blob([res.data], { type: 'image/png' }))
  } catch (err: unknown) {
    if (err && typeof err === 'object' && 'isAxiosError' in err) {
      const axiosErr = err as import('axios').AxiosError
      if (axiosErr.response?.data) {
        try {
          const text = axiosErr.response.data instanceof Blob
            ? await axiosErr.response.data.text()
            : String(axiosErr.response.data)
          const json = JSON.parse(text)
          errorMsg.value = json.detail || `请求失败（${axiosErr.response.status}）`
        } catch {
          errorMsg.value = axiosErr.message || '连接失败，后端服务是否已启动？'
        }
      } else {
        errorMsg.value = axiosErr.message || '连接失败，后端服务是否已启动？'
      }
    } else if (err instanceof Error) {
      errorMsg.value = err.message
    } else {
      errorMsg.value = '未知错误'
    }
  } finally {
    loading.value = false
  }
}

function download() {
  if (!generatedUrl.value) return
  const a = document.createElement('a')
  a.href = generatedUrl.value
  a.download = `facade_${Date.now()}.png`
  a.click()
}

function reset() {
  cleanupUrls()
  selectedFile.value = null
  previewUrl.value = null
  generatedUrl.value = null
  errorMsg.value = null
  if (fileInput.value) fileInput.value.value = ''
}

function openModal() {
  if (generatedUrl.value) modalSrc.value = generatedUrl.value
}
</script>

<template>
  <div class="generate-page">
    <div class="page-header">
      <h2>立面图生成器</h2>
      <p class="page-desc">上传语义分割图，生成建筑立面图</p>
    </div>

    <!-- Upload Zone -->
    <div
      v-if="!previewUrl"
      class="upload-zone"
      :class="{ 'drag-over': dragOver }"
      @dragover.prevent="dragOver = true"
      @dragleave.prevent="dragOver = false"
      @drop.prevent="onDrop"
      @click="fileInput?.click()"
    >
      <div class="upload-icon">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M12 16V4m0 0L8 8m4-4l4 4" stroke-linecap="round" stroke-linejoin="round" />
          <path d="M4 16v2a2 2 0 002 2h12a2 2 0 002-2v-2" stroke-linecap="round" />
        </svg>
      </div>
      <p class="upload-text">拖拽图片到此处，或点击上传</p>
      <p class="upload-hint">支持 PNG / JPG 格式</p>
      <input
        ref="fileInput"
        type="file"
        accept="image/*"
        class="visually-hidden"
        @change="onFileSelect"
      />
    </div>

    <!-- Result Area -->
    <div v-else class="result-area">
      <div class="panels">
        <div class="panel">
          <h3 class="panel-title">输入（语义分割图）</h3>
          <img :src="previewUrl" alt="Input image" class="panel-img" />
        </div>
        <div class="panel">
          <h3 class="panel-title">输出（建筑立面图）</h3>
          <div v-if="loading" class="panel-placeholder">
            <div class="spinner" />
            <span>生成中...</span>
          </div>
          <img
            v-else-if="generatedUrl"
            :src="generatedUrl"
            alt="生成的立面图"
            class="panel-img clickable"
            @click="openModal"
          />
          <div v-else class="panel-placeholder">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" class="placeholder-icon">
              <path d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" stroke-linecap="round" />
            </svg>
            <span>等待生成</span>
          </div>
        </div>
      </div>

      <div class="actions">
        <button
          v-if="!generatedUrl && !loading"
          class="btn btn-primary"
          @click="generate"
        >
          生成立面图
        </button>
        <button
          v-if="generatedUrl"
          class="btn btn-primary"
          @click="download"
        >
          下载图片
        </button>
        <button class="btn btn-secondary" @click="reset">
          重新上传
        </button>
      </div>
    </div>

    <!-- Error Message -->
    <div v-if="errorMsg" class="error-bar">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="error-icon">
        <circle cx="12" cy="12" r="10" />
        <path d="M12 8v4m0 4h.01" stroke-linecap="round" />
      </svg>
      {{ errorMsg }}
    </div>
  </div>

  <!-- Zoom Modal -->
  <Teleport to="body">
    <div v-if="modalSrc" class="modal-overlay" @click.self="modalSrc = null">
      <button class="modal-close" @click="modalSrc = null">&times;</button>
      <img :src="modalSrc" alt="立面图（放大）" class="modal-img" />
    </div>
  </Teleport>
</template>

<style scoped>
.generate-page {
  max-width: 860px;
  margin: 0 auto;
  padding: 32px 24px 60px;
}

.page-header {
  margin-bottom: 28px;
}

.page-header h2 {
  font-size: 24px;
  font-weight: 700;
  margin-bottom: 4px;
}

.page-desc {
  font-size: 14px;
  color: var(--text-secondary);
}

/* ── Inherited global styles ──────────────────── */
/* The following styles are defined in the global style.css:
   .upload-zone, .upload-icon, .upload-text, .upload-hint,
   .visually-hidden, .result-area, .panels, .panel,
   .panel-title, .panel-img, .panel-placeholder, .placeholder-icon,
   .spinner, .actions, .btn, .btn-primary, .btn-secondary,
   .error-bar, .error-icon, .modal-overlay, .modal-img, .modal-close
   This scoped block only adds spacing overrides. */
</style>

/**
 * Axios instance -- unified HTTP client.
 *
 * - Automatically reads the token from localStorage and attaches it to request headers.
 * - On 401 response, automatically clears the expired token and redirects to the login page.
 */

import axios from 'axios'
import type { AxiosError, InternalAxiosRequestConfig } from 'axios'

const http = axios.create({
  baseURL: '',               // Uses Vite proxy; write paths as /api/xxx
  timeout: 120_000,          // Model inference may be slow
  // Do not set a default Content-Type; let axios decide based on data type
  // (JSON -> application/json, FormData -> multipart/form-data)
})

/* ── Request Interceptor: auto-attach Bearer Token ────────────────── */

http.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = localStorage.getItem('token')
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

/* ── Response Interceptor: clear token and redirect on 401 ───────── */

http.interceptors.response.use(
  (res) => res,
  (err: AxiosError) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('token')
      // Avoid infinite redirect loop on the login page itself
      if (window.location.hash !== '#/login') {
        window.location.hash = '#/login'
      }
    }
    return Promise.reject(err)
  },
)

export default http

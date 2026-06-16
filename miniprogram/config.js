/**
 * Mini Program configuration -- API base URL and environment switching.
 */
const CONFIG = {
  // Local development (enable "ignore valid domain names" in WeChat DevTools)
  development: {
    BASE_URL: 'http://localhost:8000',
  },
  // Production environment
  production: {
    BASE_URL: 'https://your-domain.com',
  },
}

// ── Switch here ─────────────────────────────────────────────
const CURRENT_ENV = 'development'
// ─────────────────────────────────────────────────────────────

function getBaseUrl() {
  return CONFIG[CURRENT_ENV].BASE_URL
}

module.exports = {
  getBaseUrl,
  CONFIG,
  CURRENT_ENV,
}

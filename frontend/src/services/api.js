import axios from 'axios'

export const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const KEY = 'sb_tokens'

export const tokenStore = {
  get: () => { try { return JSON.parse(localStorage.getItem(KEY)) } catch { return null } },
  set: (t) => localStorage.setItem(KEY, JSON.stringify(t)),
  clear: () => localStorage.removeItem(KEY),
}

const api = axios.create({ baseURL: `${API_URL}/api`, timeout: 60000 })

api.interceptors.request.use((cfg) => {
  const t = tokenStore.get()
  if (t?.access_token) cfg.headers.Authorization = `Bearer ${t.access_token}`
  return cfg
})

// One in-flight refresh shared by all failing requests
let refreshing = null
async function refresh() {
  const t = tokenStore.get()
  if (!t?.refresh_token) throw new Error('no refresh token')
  const { data } = await axios.post(`${API_URL}/api/auth/refresh`, { refresh_token: t.refresh_token })
  tokenStore.set({ access_token: data.access_token, refresh_token: data.refresh_token })
  return data
}

api.interceptors.response.use(
  (r) => r,
  async (error) => {
    const orig = error.config
    const isAuthCall = orig?.url?.includes('/auth/')
    if (error.response?.status === 401 && !orig._retry && !isAuthCall && tokenStore.get()?.refresh_token) {
      orig._retry = true
      try {
        refreshing = refreshing || refresh().finally(() => { refreshing = null })
        await refreshing
        return api(orig)
      } catch {
        tokenStore.clear()
        window.dispatchEvent(new Event('sb:logout'))
      }
    }
    return Promise.reject(error)
  },
)

/** Human-readable message from any API error. */
export function errorMessage(err, fallback = 'Something went wrong. Please try again.') {
  const e = err?.response?.data?.error
  if (e?.details?.length && e.code === 'validation_error') return e.details.map((d) => `${d.field ? d.field + ': ' : ''}${d.message}`).join('; ')
  if (e?.message) return e.message
  if (err?.code === 'ERR_NETWORK') return 'Cannot reach the server. Is the backend running?'
  return fallback
}

export default api

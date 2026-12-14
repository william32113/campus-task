export const apiUrl = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')
export const apiEnabled = Boolean(apiUrl)
const tokenKey = 'campus-api-session-v1'

export const api = {
  get token() { return sessionStorage.getItem(tokenKey) },
  set token(value) {
    if (value) sessionStorage.setItem(tokenKey, value)
    else sessionStorage.removeItem(tokenKey)
  },
  async request(path, { method = 'GET', body } = {}) {
    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), 15000)
    try {
      const response = await fetch(apiUrl + path, {
        method,
        headers: {
          ...(body ? { 'Content-Type': 'application/json' } : {}),
          ...(this.token ? { Authorization: `Bearer ${this.token}` } : {}),
        },
        body: body ? JSON.stringify(body) : undefined,
        signal: controller.signal,
      })
      if (response.status === 204) return null
      const data = await response.json()
      if (!response.ok) {
        const error = new Error(typeof data.detail === 'string' ? data.detail : '請檢查輸入內容。')
        error.status = response.status
        throw error
      }
      return data
    } catch (error) {
      if (!error.status) throw new Error('目前無法連上伺服器，請稍後重試。')
      throw error
    } finally {
      clearTimeout(timer)
    }
  },
}

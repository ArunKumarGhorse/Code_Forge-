const RAW_BASE = (import.meta.env.VITE_API_URL || '').trim().replace(/\/+$/, '')

export function apiUrl(path) {
  return RAW_BASE ? `${RAW_BASE}${path}` : path
}

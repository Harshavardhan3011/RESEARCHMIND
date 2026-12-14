import axios from 'axios'

export const mockMode = import.meta.env.VITE_API_MODE === 'mock'
export const liveWorkspaceUrl = 'https://researchmind-6ecb.onrender.com/library'
const baseURL = import.meta.env.VITE_API_BASE_URL?.trim() || 'http://localhost:8000'
export const api = axios.create({ baseURL, timeout: 30_000 })

export function errorMessage(error: unknown) {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail
    if (typeof detail === 'string' && detail.trim()) return detail
    if (Array.isArray(detail)) {
      const messages = detail.flatMap((entry) => typeof entry?.msg === 'string' ? [entry.msg] : [])
      if (messages.length) return messages.join(' · ')
    }
    if (!error.response) return error.code === 'ECONNABORTED'
      ? 'The request took too long. Please try again.'
      : 'Could not reach the RESEARCHMIND API. Check the configured API URL and try again.'
    return 'The API returned an error (HTTP ' + error.response.status + ').'
  }
  return error instanceof Error ? error.message : 'Something went wrong. Please try again.'
}

export function sourceLink(value: string | null) {
  if (!value) return null
  try {
    const url = new URL(value)
    return ['http:', 'https:'].includes(url.protocol) ? url.href : null
  } catch {
    return null
  }
}

export async function health(signal?: AbortSignal) {
  if (mockMode) return { status: 'ok' }
  return (await api.get<{ status: string }>('/api/health', { signal })).data
}

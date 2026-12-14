import { samplePapers, searchFixtures } from '../mocks/fixtures'
import type { Paper, PapersResponse, UploadResponse } from '../types/contracts'
import { api, mockMode } from './api'

export async function searchPapers(topic: string, signal?: AbortSignal): Promise<PapersResponse> {
  if (!mockMode) {
    return (await api.get<PapersResponse>('/api/papers/search', { params: { q: topic, limit: 10 }, signal })).data
  }
  const terms = topic.toLowerCase().split(/\s+/).filter(Boolean)
  return { papers: searchFixtures.filter((p) => terms.some((term) => p.title.toLowerCase().includes(term))) }
}

export async function listPapers(signal?: AbortSignal): Promise<PapersResponse> {
  if (mockMode) return { papers: samplePapers }
  return (await api.get<PapersResponse>('/api/papers', { signal })).data
}

export async function paperDetails(paperId: string, signal?: AbortSignal): Promise<Paper> {
  if (!mockMode) return (await api.get<Paper>('/api/papers/' + encodeURIComponent(paperId), { signal })).data
  const paper = samplePapers.find((item) => item.paper_id === paperId)
  if (!paper) throw new Error('This paper is no longer in the library.')
  return paper
}

export async function uploadPapers(files: File[], onProgress: (progress: number | null) => void): Promise<UploadResponse> {
  if (mockMode) throw new Error('The sample demo cannot upload PDFs. Open the live workspace.')
  const body = new FormData()
  files.forEach((file) => body.append('files', file))
  return (await api.post<UploadResponse>('/api/papers/upload', body, {
    timeout: 180_000,
    onUploadProgress: ({ loaded, total }) => onProgress(total ? Math.min(100, Math.round(loaded / total * 100)) : null),
  })).data
}

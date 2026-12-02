import { sampleAnalysis, sampleTopic } from '../mocks/fixtures'
import type { Analysis, AnalysisRequest } from '../types/contracts'
import { api, mockMode } from './api'

export async function runAnalysis(request: AnalysisRequest): Promise<Analysis> {
  if (!mockMode) return (await api.post<Analysis>('/api/analysis/run', request, { timeout: 300_000 })).data
  if (request.topic.toLowerCase() !== sampleTopic || !request.paper_ids.length
      || !request.paper_ids.every((id) => sampleAnalysis.paper_ids.includes(id))) {
    throw new Error('Fixture analysis supports the sample papers and the topic “' + sampleTopic + '”. Use “Load sample study” or connect a live API.')
  }
  const summaries = request.paper_ids.flatMap((id) => sampleAnalysis.summaries.filter((summary) => summary.paper_id === id))
  return request.paper_ids.length === 1
    ? { paper_ids: request.paper_ids, summaries, gaps: [], warnings: ['Select at least two full-text papers to generate comparison gaps.'] }
    : { ...sampleAnalysis, paper_ids: request.paper_ids, summaries }
}

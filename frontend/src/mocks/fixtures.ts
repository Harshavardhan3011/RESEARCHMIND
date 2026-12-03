import fixture from '../../../contracts/fixtures.json'
import type { Analysis, Paper } from '../types/contracts'

export const samplePapers = fixture.paper_records.map(({ pages: _pages, ...paper }) => paper as Paper)
export const searchFixtures = [...fixture.search.papers, ...samplePapers].map(
  (paper): Paper => ({ ...paper, content_status: 'metadata_only' }),
)
export const sampleAnalysis = fixture.analysis as Analysis
export const sampleTopic = fixture.analysis_request.topic

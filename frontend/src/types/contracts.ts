export interface Paper {
  paper_id: string
  title: string
  authors: string[]
  year: number | null
  abstract: string | null
  source_url: string | null
  content_status: 'full_text' | 'metadata_only'
}

export interface Summary {
  paper_id: string
  summary: string
  methodology: string[]
  datasets: string[]
  findings: string[]
  limitations: string[]
}

export interface Evidence {
  paper_id: string
  page: number
  quote: string
}

export interface Gap {
  type: 'methodology' | 'dataset' | 'performance' | 'implementation'
  description: string
  recommendation: string
  evidence: Evidence[]
}

export interface Analysis {
  paper_ids: string[]
  summaries: Summary[]
  gaps: Gap[]
  warnings: string[]
  mode?: 'offline'
  evidence_excerpts?: Evidence[]
}

export interface AnalysisRequest {
  paper_ids: string[]
  topic: string
  mode?: 'auto' | 'offline'
}

export interface PapersResponse { papers: Paper[] }
export interface UploadResponse extends PapersResponse { errors: unknown[] }

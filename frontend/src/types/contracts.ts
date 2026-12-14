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
  objectives?: string[]
  algorithms?: string[]
  performance_metrics?: string[]
  future_work?: string[]
  evidence?: Evidence[]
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
  basis?: 'stated' | 'inferred'
}

export interface Analysis {
  paper_ids: string[]
  summaries: Summary[]
  gaps: Gap[]
  warnings: string[]
  mode?: 'offline'
  evidence_excerpts?: Evidence[]
  providers_used?: Array<'openai' | 'gemini' | 'local' | 'deterministic'>
}

export interface AnalysisRequest {
  paper_ids: string[]
  topic: string
  mode?: 'auto' | 'offline'
}

export interface PapersResponse { papers: Paper[] }
export interface UploadResponse extends PapersResponse { errors: unknown[] }

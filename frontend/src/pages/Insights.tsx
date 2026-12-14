import { ArrowRight, Printer } from 'lucide-react'
import { Link } from 'react-router-dom'
import { GapCard } from '../components/insights/GapCard'
import { PageHeading } from '../components/layout/PageHeading'
import { Button } from '../components/ui/button'
import { Empty, Notice } from '../components/ui/states'
import { useLibrary } from '../hooks/research'
import { mockMode } from '../services/api'
import { useWorkspace } from '../stores/workspace'
import type { Summary } from '../types/contracts'

export function Insights() {
  const report = useWorkspace((state) => state.report)
  const markEvidenceReviewed = useWorkspace((state) => state.markEvidenceReviewed)
  const library = useLibrary()
  const lookup = (id: string) => library.data?.papers.find((paper) => paper.paper_id === id)
  const result = report?.analysis
  const offline = result?.mode === 'offline'
  const providerLabels: Record<string, string> = {
    openai: 'Powered by OpenAI',
    gemini: 'Powered by Google Gemini',
    local: 'Local Research Intelligence',
    deterministic: 'Independent NLP Analysis',
  }
  const providersUsed = result?.providers_used ?? []
  const providerLabel = providersUsed.length > 1
    ? 'Hybrid AI Analysis'
    : providersUsed.length === 1
      ? providerLabels[providersUsed[0]]
      : offline ? 'Independent NLP Analysis' : mockMode ? 'Sample report' : 'From your selected PDFs'
  const detailFields = (summary: Summary) => [
    ['Research objectives', summary.objectives ?? []],
    ['Methodology', summary.methodology],
    ['Datasets', summary.datasets],
    ['Algorithms and models', summary.algorithms ?? []],
    ['Performance metrics', summary.performance_metrics ?? []],
    ['Findings', summary.findings],
    ['Limitations', summary.limitations],
    ['Future work', summary.future_work ?? []],
  ] as const
  const citationsFor = (summary: Summary) => summary.evidence?.length
    ? summary.evidence
    : (result?.evidence_excerpts ?? []).filter((item) => item.paper_id === summary.paper_id)
  return <div className="page-stack print-report">
    <PageHeading title="Analysis report" description="See what your selected papers found, what remains unanswered, and what you could test next."
      action={report ? <Button variant="outline" className="no-print" onClick={() => window.print()}><Printer size={17} /> Print report</Button>
        : <Button asChild><Link to="/analysis">Set up analysis <ArrowRight size={17} /></Link></Button>} />
    {report && result ? <>
      <section className="panel page-stack report-intro">
        <div className="section-heading split">
          <div><h2>{report.topic}</h2><p>{result.paper_ids.length} {result.paper_ids.length === 1 ? 'paper' : 'papers'} analyzed</p></div>
          <span className="pill lavender">{providerLabel}</span>
        </div>
        <details className="report-help">
          <summary>How to read this report · తెలుగులో వివరణ</summary>
          <p><strong>AI analysis</strong> summarizes what each paper did and found. <strong>A research gap</strong> is a question the selected papers leave open. <strong>Evidence</strong> is the quote and PDF page you can check.</p>
          <p lang="te">AI Analysis అంటే మీరు ఎంచుకున్న పేపర్లలో ఏం చేశారు, ఏం కనుగొన్నారు అన్న సారాంశం. Research Gap అంటే ఆ పేపర్లు ఇంకా సమాధానం ఇవ్వని ప్రశ్న. Evidence అంటే మీరు PDFలో చూసి నిర్ధారించుకోగల వాక్యం, పేజీ నంబర్.</p>
        </details>
      </section>
      <section className="panel page-stack report-summaries">
        <div className="section-heading split"><h2>Structured paper analysis</h2>{result.summaries.length > 1 && <Link to="/comparison" className="inline-link no-print">Compare papers side by side <ArrowRight size={16} /></Link>}</div>
        {offline && <p>Analysis uses local, source-grounded NLP. Claims and citations are extracted from the selected PDFs; research gaps are marked as hypotheses.</p>}
        {result.summaries.map((summary) => <details key={summary.paper_id} open>
          <summary>{lookup(summary.paper_id)?.title ?? summary.paper_id}</summary>
          <p>{summary.summary || 'The app did not find enough evidence to summarize this paper.'}</p>
          {detailFields(summary).map(([label, values]) => values.length > 0 && <div key={label}>
            <h3>{label}</h3><ul>{values.map((value) => <li key={value}>{value}</li>)}</ul>
          </div>)}
          {citationsFor(summary).map((item) => <blockquote className="citation" key={item.quote + item.page}>
              <strong>PDF page {item.page}</strong><p>“{item.quote}”</p>
            </blockquote>)}
          {citationsFor(summary).length === 0 && <p>No verifiable source passage was returned for this paper.</p>}
        </details>)}
      </section>
      <section className="page-stack">
        <div><h2>What still needs testing</h2><p>A research gap is a question these papers leave open. Check the quoted evidence before treating it as a finding.</p></div>
        {result.gaps.length ? result.gaps.map((gap, index) => <GapCard key={index} gap={gap} lookup={lookup} onEvidenceOpen={markEvidenceReviewed} />)
          : <div className="panel"><Empty title="No supported research gap found">{result.paper_ids.length < 2 ? 'Analyze at least two papers to look for a gap.' : 'The app did not find enough evidence in the selected papers to suggest a gap.'}</Empty></div>}
      </section>
      {result.warnings.length > 0 && <details className="panel report-help"><summary>Analysis notes ({result.warnings.length})</summary>{result.warnings.map((warning, index) => <Notice key={index}>{warning}</Notice>)}</details>}
    </> : <section className="panel"><Empty title="No completed analysis yet">Choose your PDFs in the paper library and run analysis to see a report here.</Empty></section>}
  </div>
}

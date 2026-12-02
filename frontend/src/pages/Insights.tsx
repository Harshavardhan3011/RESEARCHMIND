import { ArrowRight, BookOpen, Lightbulb, Printer, Quote } from 'lucide-react'
import { Link } from 'react-router-dom'
import { GapCard } from '../components/insights/GapCard'
import { PageHeading } from '../components/layout/PageHeading'
import { Button } from '../components/ui/button'
import { Empty, Notice } from '../components/ui/states'
import { useLibrary } from '../hooks/research'
import { mockMode } from '../services/api'
import { useWorkspace } from '../stores/workspace'

export function Insights() {
  const report = useWorkspace((state) => state.report)
  const markEvidenceReviewed = useWorkspace((state) => state.markEvidenceReviewed)
  const library = useLibrary()
  const lookup = (id: string) => library.data?.papers.find((paper) => paper.paper_id === id)
  const result = report?.analysis
  return <div className="page-stack print-report">
    <PageHeading title="Research insights" description="Review evidence-backed gap hypotheses and recommended next steps."
      action={report ? <Button variant="outline" className="no-print" onClick={() => window.print()}><Printer size={17} /> Print report</Button>
        : <Button asChild><Link to="/analysis">Set up analysis <ArrowRight size={17} /></Link></Button>} />
    {report && result ? <>
      <div className="panel report-intro section-heading split"><div><h2>{report.topic}</h2><p>Analysis report</p></div>{mockMode && <span className="pill lavender">Illustrative fixture report</span>}</div>
      <div className="stats-grid">
        <div className="panel stat"><span className="feature-icon lavender"><BookOpen size={20} /></span><div><small>Papers analyzed</small><strong>{result.paper_ids.length}</strong></div></div>
        <div className="panel stat"><span className="feature-icon peach"><Lightbulb size={20} /></span><div><small>Research gaps</small><strong>{result.gaps.length}</strong></div></div>
        <div className="panel stat"><span className="feature-icon mint"><Quote size={20} /></span><div><small>Citations</small><strong>{result.gaps.reduce((count, gap) => count + gap.evidence.length, 0)}</strong></div></div>
      </div>
      {result.warnings.map((warning, index) => <Notice key={index}>{warning}</Notice>)}
      <section className="page-stack"><div className="section-heading split"><h2>Discovered gaps</h2><Link to="/comparison" className="inline-link no-print">Compare papers <ArrowRight size={16} /></Link></div>
        {result.gaps.length ? result.gaps.map((gap, index) => <GapCard key={index} gap={gap} lookup={lookup} onEvidenceOpen={markEvidenceReviewed} />)
          : <div className="panel"><Empty title="No evidence-backed gaps returned">You can still review the available summaries.</Empty></div>}
      </section>
      <section className="panel page-stack report-summaries"><h2>Paper summaries</h2>{result.summaries.map((summary) => <details key={summary.paper_id} open><summary>{lookup(summary.paper_id)?.title ?? summary.paper_id}</summary><p>{summary.summary || 'Summary unavailable.'}</p></details>)}</section>
    </> : <section className="panel"><Empty title="Your report will appear here">Run analysis to see paper summaries, research gaps, and citations.</Empty></section>}
  </div>
}

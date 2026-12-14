import { ArrowRight, Printer } from 'lucide-react'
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
  const offline = result?.mode === 'offline'
  return <div className="page-stack print-report">
    <PageHeading title="Analysis report" description="See what your selected papers found, what remains unanswered, and what you could test next."
      action={report ? <Button variant="outline" className="no-print" onClick={() => window.print()}><Printer size={17} /> Print report</Button>
        : <Button asChild><Link to="/analysis">Set up analysis <ArrowRight size={17} /></Link></Button>} />
    {report && result ? <>
      <section className="panel page-stack report-intro">
        <div className="section-heading split">
          <div><h2>{report.topic}</h2><p>{result.paper_ids.length} {result.paper_ids.length === 1 ? 'paper' : 'papers'} analyzed</p></div>
          <span className="pill lavender">{offline ? 'Evidence report · No AI provider' : mockMode ? 'Sample report' : 'From your selected PDFs'}</span>
        </div>
        <details className="report-help">
          <summary>How to read this report · తెలుగులో వివరణ</summary>
          <p><strong>AI analysis</strong> summarizes what each paper did and found. <strong>A research gap</strong> is a question the selected papers leave open. <strong>Evidence</strong> is the quote and PDF page you can check.</p>
          <p lang="te">AI Analysis అంటే మీరు ఎంచుకున్న పేపర్లలో ఏం చేశారు, ఏం కనుగొన్నారు అన్న సారాంశం. Research Gap అంటే ఆ పేపర్లు ఇంకా సమాధానం ఇవ్వని ప్రశ్న. Evidence అంటే మీరు PDFలో చూసి నిర్ధారించుకోగల వాక్యం, పేజీ నంబర్.</p>
        </details>
      </section>
      <section className="panel page-stack report-summaries">
        <div className="section-heading split"><h2>{offline ? 'Quotes from your PDFs' : 'What each paper found'}</h2>{result.summaries.length > 1 && <Link to="/comparison" className="inline-link no-print">Compare papers side by side <ArrowRight size={16} /></Link>}</div>
        {offline && <p>Quotes are selected using keywords. Compare the papers and their stated limitations to decide what needs more testing.</p>}
        {result.summaries.map((summary) => <details key={summary.paper_id} open>
          <summary>{lookup(summary.paper_id)?.title ?? summary.paper_id}</summary>
          {offline ? (
            (result.evidence_excerpts ?? []).filter((item) => item.paper_id === summary.paper_id).map((item) =>
              <blockquote className="citation" key={item.quote}><strong>PDF page {item.page}</strong><p>“{item.quote}”</p></blockquote>)
          ) : <>
            <p>{summary.summary || 'The app did not find enough evidence to summarize this paper.'}</p>
            {summary.findings.length > 0 && <ul>{summary.findings.map((finding) => <li key={finding}>{finding}</li>)}</ul>}
          </>}
          {offline && !result.evidence_excerpts?.some((item) => item.paper_id === summary.paper_id) && <p>No matching excerpt was found. Try a term used in the paper.</p>}
        </details>)}
      </section>
      {!offline && <section className="page-stack">
        <div><h2>What still needs testing</h2><p>A research gap is a question these papers leave open. Check the quoted evidence before treating it as a finding.</p></div>
        {result.gaps.length ? result.gaps.map((gap, index) => <GapCard key={index} gap={gap} lookup={lookup} onEvidenceOpen={markEvidenceReviewed} />)
          : <div className="panel"><Empty title="No supported research gap found">{result.paper_ids.length < 2 ? 'Analyze at least two papers to look for a gap.' : 'The app did not find enough evidence in the selected papers to suggest a gap.'}</Empty></div>}
      </section>}
      {result.warnings.length > 0 && <details className="panel report-help"><summary>Analysis notes ({result.warnings.length})</summary>{result.warnings.map((warning, index) => <Notice key={index}>{warning}</Notice>)}</details>}
    </> : <section className="panel"><Empty title="No completed analysis yet">Choose your PDFs in the paper library and run analysis to see a report here.</Empty></section>}
  </div>
}

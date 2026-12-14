import { ArrowRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import { ComparisonMatrix } from '../components/analysis/ComparisonMatrix'
import { PageHeading } from '../components/layout/PageHeading'
import { Button } from '../components/ui/button'
import { Empty, Notice } from '../components/ui/states'
import { useLibrary } from '../hooks/research'
import { useWorkspace } from '../stores/workspace'

export function Comparison() {
  const report = useWorkspace((state) => state.report)
  const library = useLibrary()
  const titleFor = (id: string) => library.data?.papers.find((paper) => paper.paper_id === id)?.title ?? id
  const summaries = report?.analysis.summaries ?? []
  return <div className="page-stack">
    <PageHeading title="Paper comparison" description={report?.analysis.mode === 'offline' ? "Compare source-grounded local extractions. Check the cited PDF pages when reviewing a finding." : "Compare the objectives, methods, datasets, findings, and limitations reported for each study."}
      action={<Button variant="outline" asChild><Link to={report ? '/insights' : '/analysis'}>{report ? 'View research insights' : 'Set up analysis'} <ArrowRight size={17} /></Link></Button>} />
    <section className="panel page-stack">
      {report && <div className="section-heading"><div><h2>Comparison matrix</h2><p>Topic · {report.topic}</p></div></div>}
      {summaries.length > 1 ? <ComparisonMatrix summaries={summaries} titleFor={titleFor} /> : <Empty title="At least two analyzed papers are needed">Select and analyze multiple full-text papers to compare them.</Empty>}
    </section>
    {report?.analysis.warnings.map((warning, index) => <Notice key={index}>{warning}</Notice>)}
  </div>
}

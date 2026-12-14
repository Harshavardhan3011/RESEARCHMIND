import { useIsMutating, useMutation } from '@tanstack/react-query'
import { ArrowRight, FlaskConical, LoaderCircle } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { PageHeading } from '../components/layout/PageHeading'
import { PaperRow } from '../components/papers/PaperRow'
import { Button } from '../components/ui/button'
import { Empty, Notice, Skeleton } from '../components/ui/states'
import { useSelection } from '../hooks/research'
import { samplePapers, sampleTopic } from '../mocks/fixtures'
import { runAnalysis } from '../services/analysis'
import { errorMessage, mockMode } from '../services/api'
import { useWorkspace } from '../stores/workspace'
import type { AnalysisRequest } from '../types/contracts'

const analysisKey = ['run-analysis'] as const

export function AnalysisPage() {
  const navigate = useNavigate()
  const topic = useWorkspace((state) => state.topic)
  const setTopic = useWorkspace((state) => state.setTopic)
  const setReport = useWorkspace((state) => state.setReport)
  const clearReport = useWorkspace((state) => state.clearReport)
  const togglePaper = useWorkspace((state) => state.togglePaper)
  const loadSelection = useWorkspace((state) => state.loadSelection)
  const { query, selected } = useSelection()
  const pending = useIsMutating({ mutationKey: analysisKey }) > 0
  const mutation = useMutation({
    mutationKey: analysisKey, mutationFn: runAnalysis,
    onSuccess: (result, request) => setReport(request.topic, result),
  })
  const canRun = query.isSuccess && Boolean(topic.trim()) && selected.length > 0 && !pending
  function submitAnalysis(mode?: AnalysisRequest['mode']) {
    if (!canRun) return
    const request: AnalysisRequest = {
      topic: topic.trim(), paper_ids: selected.map((paper) => paper.paper_id), ...(mode && { mode }),
    }
    clearReport()
    mutation.mutate(request, { onSuccess: () => navigate('/insights') })
  }

  return <div className="page-stack">
    <PageHeading title="AI analysis" description={mockMode ? "Try the workflow with the built-in sample papers." : "The app reads your selected PDFs and explains what each study did and found."}
      action={mockMode ? <Button variant="outline" onClick={() => loadSelection(sampleTopic, samplePapers)} disabled={pending}>Load sample study</Button> : undefined} />
    <form className="panel page-stack" onSubmit={(event) => { event.preventDefault(); submitAnalysis() }}>
      <div className="section-heading"><span className="feature-icon lavender"><FlaskConical size={21} /></span><div><h2>Configure analysis</h2><p>{selected.length} full-text {selected.length === 1 ? 'paper' : 'papers'} selected</p></div></div>
      <div className="field"><label htmlFor="analysis-topic">Research topic</label><input className="input" id="analysis-topic" value={topic} disabled={pending} onChange={(event) => setTopic(event.target.value)} required placeholder="e.g. crop disease" /></div>
      <div>
        <div className="section-heading split"><h3>Selected papers</h3><Link className="inline-link" to="/library">Open library <ArrowRight size={15} /></Link></div>
        {query.isPending && <Skeleton />}
        {query.isError && <Notice error retry={() => void query.refetch()}>{errorMessage(query.error)}</Notice>}
        {query.isSuccess && (selected.length ? selected.map((paper) => <PaperRow key={paper.paper_id} paper={paper} checked onSelect={pending ? undefined : () => togglePaper(paper)} />)
          : <Empty title="Select at least one full-text paper">Choose saved papers in your library.</Empty>)}
      </div>
      {selected.length === 1 && <Notice>One paper gives you a summary. Select at least two papers to compare them and look for what still needs testing.</Notice>}
      {mutation.isError && <Notice error retry={canRun ? () => submitAnalysis(mutation.variables?.mode) : undefined}>{errorMessage(mutation.error)}</Notice>}
      {pending && <div className="analysis-pending" role="status"><LoaderCircle className="spinner" size={20} /> Analyzing your papers and checking evidence…</div>}
      <div className="form-actions">
        <Button type="submit" disabled={!canRun}><FlaskConical size={17} /> {pending ? 'Analyzing…' : mockMode ? 'Run sample analysis' : 'Analyze selected PDFs'}</Button>
        {!mockMode && <Button type="button" variant="outline" disabled={!canRun} onClick={() => submitAnalysis('offline')}>Analyze offline (no external AI)</Button>}
      </div>
      {!mockMode && <p className="muted-small">Without OpenAI, the report shows quotes and page numbers from your PDFs.</p>}
    </form>
  </div>
}

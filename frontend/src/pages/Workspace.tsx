import type { FormEvent } from 'react'
import { ArrowRight, ArrowUpRight, BookOpen, CheckCircle2, Circle, ClipboardList, FileSearch, FlaskConical, GitCompareArrows, Lightbulb, Plus, Search, Sparkles } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { PageHeading } from '../components/layout/PageHeading'
import { ResearchHero } from '../components/layout/ResearchHero'
import { PaperRow } from '../components/papers/PaperRow'
import { UploadBox } from '../components/papers/UploadBox'
import { Button } from '../components/ui/button'
import { Empty, Notice, Skeleton } from '../components/ui/states'
import { useSelection } from '../hooks/research'
import { samplePapers, sampleTopic } from '../mocks/fixtures'
import { errorMessage, mockMode } from '../services/api'
import { useWorkspace } from '../stores/workspace'

export function Workspace() {
  const navigate = useNavigate()
  const topic = useWorkspace((state) => state.topic)
  const setTopic = useWorkspace((state) => state.setTopic)
  const togglePaper = useWorkspace((state) => state.togglePaper)
  const loadSelection = useWorkspace((state) => state.loadSelection)
  const report = useWorkspace((state) => state.report)
  const evidenceReviewed = useWorkspace((state) => state.evidenceReviewed)
  const { query, papers, selected } = useSelection()
  const selectedIds = new Set(selected.map((paper) => paper.paper_id))
  const milestones = [
    { label: 'Set a research topic', detail: 'Define what you want to investigate.', done: Boolean(topic.trim()) },
    { label: 'Select full-text papers', detail: 'Choose saved PDFs in your library.', done: selected.length > 0 },
    { label: 'Run AI analysis', detail: 'Extract methods, findings, and limitations.', done: Boolean(report) },
    { label: 'Review the evidence', detail: 'Check gap claims against the source.', done: evidenceReviewed },
  ]
  const selectedCount = selected.length + (selected.length === 1 ? ' paper' : ' papers')

  function searchTopic(event: FormEvent) {
    event.preventDefault()
    if (topic.trim()) navigate('/explore?q=' + encodeURIComponent(topic.trim()))
  }

  return <div className="workspace">
    <PageHeading title="Research workspace" description="Discover papers, compare findings, and uncover evidence-backed research gaps."
      action={<Button asChild><Link to="/analysis"><Plus size={17} /> Start analysis</Link></Button>} />
    <div className="workspace-grid">
      <div className="workspace-primary">
        <ResearchHero title="Find the gaps in the literature." description="Search for a topic or bring your own papers. Trace every suggested gap back to the source.">
          <Button asChild><Link to="/explore"><Search size={16} /> Explore papers <ArrowRight size={16} /></Link></Button>
          {mockMode && <Button variant="outline" onClick={() => loadSelection(sampleTopic, samplePapers)}>Load sample study</Button>}
        </ResearchHero>
        <div className="stats-grid">
          <div className="panel stat"><span className="feature-icon lavender"><BookOpen size={20} /></span><div><small>Saved papers</small><strong>{query.isSuccess ? papers.length : '—'}</strong></div></div>
          <div className="panel stat"><span className="feature-icon mint"><ClipboardList size={20} /></span><div><small>Selected for analysis</small><strong>{query.isSuccess ? selected.length : '—'}</strong></div></div>
          <div className="panel stat"><span className="feature-icon peach"><Lightbulb size={20} /></span><div><small>Identified gaps</small><strong>{report?.analysis.gaps.length ?? '—'}</strong></div></div>
        </div>
        <div className="workspace-inputs">
          <section className="panel topic-card">
            <div className="section-heading"><span className="feature-icon lavender"><FileSearch size={19} /></span><div><h2>Research topic</h2><p>Frame your search or analysis.</p></div></div>
            <form onSubmit={searchTopic}>
              <label htmlFor="workspace-topic" className="sr-only">Research topic</label>
              <input className="input" id="workspace-topic" placeholder="e.g. crop disease" value={topic} onChange={(event) => setTopic(event.target.value)} />
              <Button variant="outline" type="submit" disabled={!topic.trim()}>Search topic <ArrowRight size={15} /></Button>
            </form>
          </section>
          <section className="panel upload-card">
            <div className="section-heading"><div><h2>Add papers</h2><p>Upload PDFs to your library.</p></div></div>
            <UploadBox compact />
          </section>
        </div>
        <section className="panel recent">
          <div className="section-heading split"><div><h2>Recent papers</h2><p>Select full-text papers to include in your analysis.</p></div><Link className="inline-link" to="/library">View library <ArrowUpRight size={15} /></Link></div>
          {query.isPending && <Skeleton />}
          {query.isError && <Notice error retry={() => void query.refetch()}>{errorMessage(query.error)}</Notice>}
          {query.isSuccess && (papers.length ? papers.slice(-4).reverse().map((paper) => <PaperRow key={paper.paper_id} paper={paper} checked={selectedIds.has(paper.paper_id)} onSelect={() => togglePaper(paper)} />) : <Empty title="Your library is empty">Upload a paper to get started.</Empty>)}
        </section>
      </div>
      <aside className="workspace-rail" aria-label="Workspace tools">
        <section className="panel rail-panel">
          <div className="section-heading"><span className="feature-icon lavender"><Sparkles size={19} /></span><div><h2>Research workflow</h2><p>From papers to insights</p></div></div>
          <ol className="workflow">
            {milestones.map(({ label, detail, done }) => <li key={label} className={done ? 'done' : ''}><span className="workflow-dot">{done ? <CheckCircle2 size={17} aria-label="Complete" /> : <Circle size={14} aria-label="Pending" />}</span><div><strong>{label}</strong><small>{detail}</small></div></li>)}
          </ol>
        </section>
        <section className="panel rail-panel selection-panel">
          <div className="section-heading split"><div><h2>Analysis queue</h2><p>{selectedCount} selected</p></div><span className="feature-icon mint"><FlaskConical size={18} /></span></div>
          {selected.length ? <ul className="queue">{selected.map((paper) => <li key={paper.paper_id}>{paper.title}</li>)}</ul> : <p className="muted-small">Choose full-text papers from your library.</p>}
          <Button variant={selected.length ? 'primary' : 'outline'} asChild><Link to={selected.length ? '/analysis' : '/library'}>{selected.length ? 'Review selection' : 'Open paper library'}<ArrowRight size={16} /></Link></Button>
        </section>
        <section className="rail-links" aria-label="Results shortcuts">
          <Link to="/comparison"><GitCompareArrows size={17} /> Paper comparison <ArrowUpRight size={14} /></Link>
          <Link to="/insights"><Lightbulb size={17} /> Research insights <ArrowUpRight size={14} /></Link>
        </section>
      </aside>
    </div>
  </div>
}

import { useState } from 'react'
import { ArrowRight, BookOpen, FileText, GitCompareArrows, Lightbulb, Search } from 'lucide-react'
import { Link } from 'react-router-dom'
import { ResearchHero } from '../components/layout/ResearchHero'
import { Button } from '../components/ui/button'
import { sampleAnalysis } from '../mocks/fixtures'
import { mockMode } from '../services/api'

const steps = [
  { icon: Search, title: 'Discover papers', detail: 'Search for academic publications and visit the original sources.' },
  { icon: BookOpen, title: 'Build a library', detail: 'Upload PDFs and select the full-text papers relevant to your topic.' },
  { icon: GitCompareArrows, title: 'Compare studies', detail: 'See methods, datasets, findings, and limitations side by side.' },
  { icon: Lightbulb, title: 'Identify research gaps', detail: 'Review hypotheses alongside quotes from the cited pages.' },
]

export function Landing() {
  const [tab, setTab] = useState<'gap' | 'evidence'>('gap')
  const example = sampleAnalysis.gaps[0]
  return <div className="page-stack landing">
    <div className="sr-only"><h1>RESEARCHMIND</h1></div>
    <ResearchHero title="A clearer path through the literature." description="Discover papers, compare studies, and see the evidence behind each proposed research gap.">
      <Button asChild><Link to="/workspace">Start research <ArrowRight size={17} /></Link></Button>
      {mockMode && <Button variant="outline" asChild><a href="#example">See an example</a></Button>}
    </ResearchHero>
    <section className="page-stack"><h2>How it works</h2><div className="capabilities">{steps.map(({ icon: Icon, title, detail }) =>
      <article key={title} className="panel"><span className="feature-icon lavender"><Icon size={22} /></span><h3>{title}</h3><p>{detail}</p></article>)}</div></section>
    {mockMode && <section className="panel report-example" id="example">
      <div className="section-heading split"><h2>Research gap demonstration</h2><span className="pill lavender">Illustrative</span></div>
      <div className="toggle-row"><Button variant={tab === 'gap' ? 'primary' : 'outline'} aria-pressed={tab === 'gap'} onClick={() => setTab('gap')}>Proposed gap</Button><Button variant={tab === 'evidence' ? 'primary' : 'outline'} aria-pressed={tab === 'evidence'} onClick={() => setTab('evidence')}>Source evidence</Button></div>
      {tab === 'gap' ? <><h3>Dataset gap</h3><p>{example.description}</p><p>{example.recommendation}</p></> : example.evidence.map((citation) => <blockquote className="citation" key={citation.paper_id}><span><FileText size={15} />{citation.paper_id} · Page {citation.page}</span><p>“{citation.quote}”</p></blockquote>)}
    </section>}
  </div>
}

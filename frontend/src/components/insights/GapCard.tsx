import { ArrowUpRight, FileText, Lightbulb, Quote } from 'lucide-react'
import type { Gap, Paper } from '../../types/contracts'
import { sourceLink } from '../../services/api'

const gapLabels: Record<Gap['type'], string> = {
  methodology: 'How the studies were done',
  dataset: 'What data the studies used',
  performance: 'How well the method works',
  implementation: 'How it works in practice',
}

export function GapCard({ gap, lookup, onEvidenceOpen }: { gap: Gap; lookup: (id: string) => Paper | undefined; onEvidenceOpen: () => void }) {
  return <article className="panel gap-card">
    <div className="section-heading"><span className="feature-icon peach"><Lightbulb size={21} /></span><div><h3>Open question</h3><p>{gapLabels[gap.type]} · {gap.basis === 'stated' ? 'Author-stated' : 'Inferred hypothesis'}</p></div></div>
    <p className="gap-description">{gap.description}</p>
    <div className="recommendation"><h4>What you could test next</h4><p>{gap.recommendation}</p></div>
    <div className="gap-evidence"><h4><Quote size={17} /> Where to check the evidence</h4>
      {gap.evidence.map((citation, index) => {
        const paper = lookup(citation.paper_id)
        const url = sourceLink(paper?.source_url ?? null)
        return <div className="citation" key={index}>
          <blockquote>“{citation.quote}”</blockquote>
          <details onToggle={(event) => { if (event.currentTarget.open) onEvidenceOpen() }}><summary><FileText size={15} /> {paper?.title ?? citation.paper_id} · Page {citation.page}</summary>
            <p>Paper ID {citation.paper_id} · PDF page {citation.page}</p>
            {url && <a href={url} target="_blank" rel="noreferrer" className="inline-link">Open source <ArrowUpRight size={15} /></a>}
          </details>
        </div>
      })}
    </div>
  </article>
}

import { useQuery } from '@tanstack/react-query'
import { ArrowUpRight, FileText, Search } from 'lucide-react'
import { useSearchParams } from 'react-router-dom'
import { PageHeading } from '../components/layout/PageHeading'
import { Button } from '../components/ui/button'
import { Empty, Notice, Skeleton } from '../components/ui/states'
import { errorMessage, sourceLink } from '../services/api'
import { searchPapers } from '../services/papers'

export function Explore() {
  const [params] = useSearchParams()
  return <ExploreSearch key={params.get('q') ?? ''} initialQuery={params.get('q') ?? ''} />
}

function ExploreSearch({ initialQuery }: { initialQuery: string }) {
  const [, setParams] = useSearchParams()
  const search = useQuery({
    queryKey: ['search', initialQuery],
    queryFn: ({ signal }) => searchPapers(initialQuery, signal), enabled: Boolean(initialQuery),
  })
  const papers = search.data?.papers ?? []
  return <div className="page-stack">
    <PageHeading title="Explore papers" description="Search academic papers and open their original sources." />
    <form className="panel search-panel" onSubmit={(event) => {
      event.preventDefault()
      const value = String(new FormData(event.currentTarget).get('topic') ?? '').trim()
      if (value === initialQuery) { if (value) void search.refetch() }
      else setParams(value ? { q: value } : {})
    }}>
      <label htmlFor="paper-search">Research topic or keyword</label>
      <div className="input-row"><input className="input" type="search" id="paper-search" name="topic" defaultValue={initialQuery} placeholder="e.g. crop disease" required /><Button type="submit"><Search size={17} /> Search papers</Button></div>
      <p>Search results provide metadata. Upload a PDF to analyze its full text.</p>
    </form>
    {!initialQuery && <section className="panel"><Empty title="Find papers for your topic">Enter a topic, keyword, or paper title.</Empty></section>}
    {initialQuery && search.isPending && <section className="panel"><Skeleton /></section>}
    {search.isError && <Notice error retry={() => void search.refetch()}>{errorMessage(search.error)}</Notice>}
    {search.isSuccess && <div className="page-stack">
      <h2>{papers.length} {papers.length === 1 ? 'result' : 'results'} for “{initialQuery}”</h2>
      {papers.length === 0 && <section className="panel"><Empty title="No papers found">Try a broader topic or a different keyword.</Empty></section>}
      {papers.map((paper) => {
        const url = sourceLink(paper.source_url)
        return <article className="panel search-result" key={paper.paper_id}>
          <div className="section-heading split"><div className="section-heading"><span className="feature-icon lavender"><FileText size={19} /></span><div><h3>{paper.title}</h3><p>{paper.authors.join(', ') || 'Authors unavailable'} · {paper.year ?? 'Year unavailable'}</p></div></div>
            <span className="pill neutral">Metadata only</span></div>
          <details><summary>Abstract</summary><p>{paper.abstract || 'Abstract unavailable.'}</p></details>
          {url ? <a className="inline-link" href={url} target="_blank" rel="noreferrer">Open original source <ArrowUpRight size={16} /></a> : <small className="muted-small">Source link unavailable</small>}
        </article>
      })}
    </div>}
  </div>
}

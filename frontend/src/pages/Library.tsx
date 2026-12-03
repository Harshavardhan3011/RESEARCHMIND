import { useEffect, useRef, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ArrowRight, ArrowUpRight, X } from 'lucide-react'
import { Link } from 'react-router-dom'
import { PageHeading } from '../components/layout/PageHeading'
import { PaperRow } from '../components/papers/PaperRow'
import { UploadBox } from '../components/papers/UploadBox'
import { Button } from '../components/ui/button'
import { Empty, Notice, Skeleton } from '../components/ui/states'
import { useSelection } from '../hooks/research'
import { errorMessage, sourceLink } from '../services/api'
import { paperDetails } from '../services/papers'
import { useWorkspace } from '../stores/workspace'

export function Library() {
  const { query, papers, selected } = useSelection()
  const togglePaper = useWorkspace((state) => state.togglePaper)
  const [activeId, setActiveId] = useState('')
  const dialog = useRef<HTMLDialogElement>(null)
  const selectedIds = new Set(selected.map((paper) => paper.paper_id))
  const details = useQuery({ queryKey: ['paper', activeId], queryFn: ({ signal }) => paperDetails(activeId, signal), enabled: Boolean(activeId) })
  const url = sourceLink(details.data?.source_url ?? null)

  useEffect(() => {
    if (activeId) dialog.current?.showModal()
    else dialog.current?.close()
  }, [activeId])

  return <div className="page-stack">
    <PageHeading title="Paper library" description="Upload and manage the full-text papers you want to analyze."
      action={<Button asChild><Link to="/analysis">Review selection <ArrowRight size={17} /></Link></Button>} />
    <section className="panel page-stack"><h2>Upload research PDFs</h2><UploadBox /></section>
    <section className="panel page-stack">
      <div className="section-heading split"><div><h2>Saved papers</h2><p>{selected.length} selected for analysis</p></div></div>
      {query.isPending && <Skeleton />}
      {query.isError && <Notice error retry={() => void query.refetch()}>{errorMessage(query.error)}</Notice>}
      {query.isSuccess && (papers.length
        ? <div>{papers.map((paper) => <PaperRow key={paper.paper_id} paper={paper} checked={selectedIds.has(paper.paper_id)}
            onSelect={() => togglePaper(paper)} onDetails={() => setActiveId(paper.paper_id)} />)}</div>
        : <Empty title="Your library is empty">Upload PDF files to get started.</Empty>)}
    </section>
    <dialog className="panel help-dialog" ref={dialog} onClose={() => setActiveId('')} onCancel={() => setActiveId('')} aria-labelledby="paper-details-title">
      <div className="section-heading split"><h2 id="paper-details-title">Paper details</h2><Button variant="icon" aria-label="Close paper details" onClick={() => setActiveId('')}><X size={20} /></Button></div>
      {activeId && details.isPending && <Skeleton />}
      {details.isError && <Notice error retry={() => void details.refetch()}>{errorMessage(details.error)}</Notice>}
      {details.data && <div className="page-stack detail-body">
        <h3>{details.data.title}</h3><p>{details.data.authors.join(', ') || 'Authors unavailable'} · {details.data.year ?? 'Year unavailable'}</p>
        <span className={'pill ' + (details.data.content_status === 'full_text' ? 'mint' : 'neutral')}>{details.data.content_status === 'full_text' ? 'Full text' : 'Metadata only'}</span>
        <p>{details.data.abstract || 'Abstract unavailable.'}</p>
        {url && <a className="inline-link" href={url} target="_blank" rel="noreferrer">Open original source <ArrowUpRight size={16} /></a>}
      </div>}
    </dialog>
  </div>
}

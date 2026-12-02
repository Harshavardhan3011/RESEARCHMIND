import { FileText } from 'lucide-react'
import type { Paper } from '../../types/contracts'

export function PaperRow({ paper, checked, onSelect, onDetails }: {
  paper: Paper; checked: boolean; onSelect?: () => void; onDetails?: () => void
}) {
  return <div className="paper-row">
    <span className="paper-icon"><FileText size={18} /></span>
    <div className="paper-copy">
      {onDetails ? <button className="paper-title text-button" type="button" onClick={onDetails}>{paper.title}</button> : <span className="paper-title">{paper.title}</span>}
      <small>{[paper.authors.join(', ') || 'Authors unavailable', paper.year].filter(Boolean).join(' · ')}</small>
    </div>
    {onSelect && <label className="paper-selection" title={paper.content_status === 'full_text' ? 'Select for analysis' : 'Full text is required for analysis'}>
      <input type="checkbox" aria-label={'Select ' + paper.title} disabled={paper.content_status !== 'full_text'} checked={checked} onChange={onSelect} />
    </label>}
    <span className={'pill ' + (paper.content_status === 'full_text' ? 'mint' : 'neutral')}>{paper.content_status === 'full_text' ? 'Full text' : 'Metadata only'}</span>
  </div>
}

import { useState } from 'react'
import { Search } from 'lucide-react'
import type { Summary } from '../../types/contracts'

const fields = [
  ['methodology', 'How they tested it'], ['datasets', 'What data they used'], ['findings', 'What they found'], ['limitations', 'Limits of the study'],
] as const

export function ComparisonMatrix({ summaries, titleFor }: { summaries: Summary[]; titleFor: (id: string) => string }) {
  const [search, setSearch] = useState('')
  const normalized = search.trim().toLowerCase()
  const rows = fields.filter(([field, label]) => !normalized || label.toLowerCase().includes(normalized) || summaries.some(
    (summary) => titleFor(summary.paper_id).toLowerCase().includes(normalized) || summary[field].some((item) => item.toLowerCase().includes(normalized)),
  ))
  return <>
    <div className="matrix-search"><Search size={17} /><input type="search" className="input" placeholder="Search the comparison" aria-label="Search the comparison" value={search} onChange={(event) => setSearch(event.target.value)} /></div>
    {rows.length > 0 ? <div className="matrix-scroll" tabIndex={0} aria-label="Scrollable paper comparison"><table className="matrix">
      <thead><tr><th scope="col">Parameter</th>{summaries.map((summary) => <th scope="col" key={summary.paper_id}>{titleFor(summary.paper_id)}</th>)}</tr></thead>
      <tbody>{rows.map(([field, label]) => <tr key={field}><th scope="row">{label}</th>{summaries.map((summary) => <td key={summary.paper_id}>
        {summary[field].length ? <details><summary>{summary[field][0]}</summary><ul>{summary[field].map((item, index) => <li key={index}>{item}</li>)}</ul></details> : <span className="muted-small">Unavailable</span>}
      </td>)}</tr>)}</tbody>
    </table></div> : <p className="muted-small">No comparison fields match “{search}”.</p>}
  </>
}

import { useQuery } from '@tanstack/react-query'
import { listPapers } from '../services/papers'
import { useWorkspace } from '../stores/workspace'

export const libraryKey = ['library'] as const

export function useLibrary() {
  return useQuery({ queryKey: libraryKey, queryFn: ({ signal }) => listPapers(signal) })
}

export function useSelection() {
  const query = useLibrary()
  const paperIds = useWorkspace((state) => state.paperIds)
  const papers = query.data?.papers ?? []
  const selected = paperIds.flatMap((id) => papers.filter((paper) => paper.paper_id === id && paper.content_status === 'full_text'))
  return { query, papers, selected }
}

import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { mockMode } from '../services/api'
import type { Analysis, Paper } from '../types/contracts'

interface WorkspaceState {
  topic: string
  paperIds: string[]
  theme: 'light' | 'dark'
  report: { topic: string; analysis: Analysis } | null
  evidenceReviewed: boolean
  toast: string | null
  setTopic: (topic: string) => void
  togglePaper: (paper: Paper) => void
  selectPapers: (papers: Paper[]) => void
  clearReport: () => void
  loadSelection: (topic: string, papers: Paper[]) => void
  setReport: (topic: string, analysis: Analysis) => void
  markEvidenceReviewed: () => void
  dismissToast: () => void
  toggleTheme: () => void
}

export const useWorkspace = create<WorkspaceState>()(persist((set) => ({
  topic: '',
  paperIds: [],
  theme: 'light',
  report: null,
  evidenceReviewed: false,
  toast: null,
  setTopic: (topic) => set({ topic }),
  togglePaper: (paper) => {
    if (paper.content_status !== 'full_text') return
    set(({ paperIds }) => ({
      paperIds: paperIds.includes(paper.paper_id)
        ? paperIds.filter((id) => id !== paper.paper_id)
        : [...paperIds, paper.paper_id],
    }))
  },
  loadSelection: (topic, papers) => set({
    topic,
    paperIds: papers.filter((paper) => paper.content_status === 'full_text').map((paper) => paper.paper_id),
    toast: 'Sample topic and papers loaded.',
  }),
  selectPapers: (papers) => set(({ paperIds }) => ({
    paperIds: [...new Set([...paperIds, ...papers.filter((paper) => paper.content_status === 'full_text').map((paper) => paper.paper_id)])],
  })),
  clearReport: () => set({ report: null, evidenceReviewed: false, toast: null }),
  setReport: (topic, analysis) => set({ report: { topic, analysis }, evidenceReviewed: false, toast: 'Analysis report ready.' }),
  markEvidenceReviewed: () => set({ evidenceReviewed: true }),
  dismissToast: () => set({ toast: null }),
  toggleTheme: () => set(({ theme }) => ({ theme: theme === 'light' ? 'dark' : 'light' })),
}), {
  name: 'researchmind-workspace-' + (mockMode ? 'preview' : 'live'),
  partialize: ({ topic, paperIds, theme }) => ({ topic, paperIds, theme }),
}))

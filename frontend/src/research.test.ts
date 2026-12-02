import { afterEach, describe, expect, it, vi } from 'vitest'
import { AxiosHeaders } from 'axios'
import { validateFiles, uploadError } from './utils/uploads'

afterEach(() => {
  vi.unstubAllEnvs()
  vi.unstubAllGlobals()
  vi.resetModules()
})

describe('upload validation', () => {
  it('keeps valid PDFs and reports each invalid file', () => {
    const good = new File(['%PDF-1.4'], 'study.PDF', { type: 'application/pdf' })
    const wrong = new File(['text'], 'notes.txt', { type: 'text/plain' })
    const empty = new File([], 'empty.pdf')
    expect(validateFiles([good, wrong, empty])).toEqual({
      accepted: [good],
      errors: ['notes.txt must be a PDF.', 'empty.pdf is empty.'],
    })
    expect(uploadError({ filename: 'bad.pdf', detail: 'No selectable text' })).toBe('bad.pdf — No selectable text')
  })
})

describe('fixture research flow', () => {
  it('exposes search metadata and never selects metadata-only papers', async () => {
    vi.stubEnv('VITE_API_MODE', 'mock')
    vi.stubGlobal('window', {
      localStorage: { getItem: vi.fn(() => null), setItem: vi.fn(), removeItem: vi.fn() },
    })
    const { searchPapers, listPapers } = await import('./services/papers')
    const { useWorkspace } = await import('./stores/workspace')
    const result = await searchPapers('crop')
    expect(result.papers).toHaveLength(2)
    expect(result.papers.every((paper) => paper.content_status === 'metadata_only')).toBe(true)
    const state = useWorkspace.getState()
    state.togglePaper(result.papers[0])
    expect(useWorkspace.getState().paperIds).toEqual([])
    const { papers } = await listPapers()
    state.loadSelection('crop disease', papers)
    expect(useWorkspace.getState().paperIds).toEqual(['P001', 'P002'])
    expect(await searchPapers('completely unrelated phrase')).toEqual({ papers: [] })
  })

  it('reports partial uploads and requires fixture inputs for a report', async () => {
    vi.stubEnv('VITE_API_MODE', 'mock')
    const { uploadPapers, listPapers } = await import('./services/papers')
    const { runAnalysis } = await import('./services/analysis')
    const result = await uploadPapers([
      new File(['%PDF-1.4'], 'preview.pdf'), new File(['bad header'], 'invalid.pdf'),
    ], vi.fn())
    expect(result.papers.map((paper) => paper.content_status)).toEqual(['metadata_only'])
    expect(result.errors).toEqual(['invalid.pdf is missing a PDF signature.'])
    expect((await listPapers()).papers).toHaveLength(3)
    await expect(runAnalysis({ paper_ids: [result.papers[0].paper_id], topic: 'crop disease' })).rejects.toThrow('Fixture analysis')
    const single = await runAnalysis({ paper_ids: ['P001'], topic: 'crop disease' })
    expect(single.gaps).toEqual([])
    expect(single.warnings).toHaveLength(1)
    const comparison = await runAnalysis({ paper_ids: ['P001', 'P002'], topic: 'crop disease' })
    expect(comparison.gaps[0].evidence).toMatchObject([{ paper_id: 'P001', page: 2 }, { paper_id: 'P002', page: 2 }])
  })
})

describe('live API integration', () => {
  it('uses the shared search parameters, repeated file field, and analysis request', async () => {
    vi.stubEnv('VITE_API_MODE', 'live')
    const { api } = await import('./services/api')
    const { searchPapers, uploadPapers } = await import('./services/papers')
    const { runAnalysis } = await import('./services/analysis')
    const adapter = vi.fn(async (config) => ({
      config, data: { papers: [], errors: [] }, headers: {}, status: 200, statusText: 'OK',
    }))
    api.defaults.adapter = adapter
    const files = [new File(['a'], 'a.pdf'), new File(['b'], 'b.pdf')]
    await searchPapers('crop disease')
    await uploadPapers(files, vi.fn())
    await runAnalysis({ paper_ids: ['P001'], topic: 'crop disease' })
    expect(adapter.mock.calls.map(([request]) => request.url)).toEqual(['/api/papers/search', '/api/papers/upload', '/api/analysis/run'])
    expect(adapter.mock.calls[0][0].params).toEqual({ q: 'crop disease', limit: 10 })
    expect(adapter.mock.calls[1][0].data.getAll('files').map((file: File) => file.name)).toEqual(['a.pdf', 'b.pdf'])
    expect(JSON.parse(adapter.mock.calls[2][0].data)).toEqual({ paper_ids: ['P001'], topic: 'crop disease' })
  })

  it('preserves API errors and filters unsafe source links', async () => {
    const { errorMessage, sourceLink } = await import('./services/api')
    const { AxiosError } = await import('axios')
    const config = { headers: new AxiosHeaders() }
    const providerError = new AxiosError('Provider unavailable', 'ERR_BAD_RESPONSE', config, undefined, {
      config, data: { detail: 'The evidence model is unavailable.' }, status: 503, statusText: 'Unavailable', headers: {},
    })
    expect(errorMessage(providerError)).toBe('The evidence model is unavailable.')
    expect(sourceLink('javascript:alert(1)')).toBeNull()
    expect(sourceLink('https://example.org/paper')).toBe('https://example.org/paper')
  })
})

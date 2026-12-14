import { useRef, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { CheckCircle2, CloudUpload, FileUp, LoaderCircle } from 'lucide-react'
import { Link } from 'react-router-dom'
import { libraryKey } from '../../hooks/research'
import { errorMessage, liveWorkspaceUrl, mockMode } from '../../services/api'
import { uploadPapers } from '../../services/papers'
import { useWorkspace } from '../../stores/workspace'
import { uploadError, validateFiles } from '../../utils/uploads'
import { Button } from '../ui/button'
import { Notice } from '../ui/states'

export function UploadBox({ compact = false }: { compact?: boolean }) {
  const input = useRef<HTMLInputElement>(null)
  const queryClient = useQueryClient()
  const [dragging, setDragging] = useState(false)
  const [progress, setProgress] = useState<number | null>(null)
  const [errors, setErrors] = useState<string[]>([])
  const [added, setAdded] = useState(0)
  const selectPapers = useWorkspace((state) => state.selectPapers)
  const upload = useMutation({
    mutationFn: (files: File[]) => uploadPapers(files, setProgress),
    onSuccess: async (result) => {
      const readable = result.papers.filter((paper) => paper.content_status === 'full_text')
      const unreadable = result.papers.filter((paper) => paper.content_status !== 'full_text')
      setAdded(readable.length)
      selectPapers(readable)
      setErrors((previous) => [
        ...previous, ...result.errors.map(uploadError),
        ...unreadable.map((paper) => paper.title + ' has no selectable text. Upload a text-based PDF or an OCR copy.'),
      ])
      await queryClient.invalidateQueries({ queryKey: libraryKey })
    },
    onError: (error) => setErrors((previous) => [...previous, errorMessage(error)]),
  })

  function handleFiles(files: File[]) {
    if (!files.length || upload.isPending) return
    const result = validateFiles(files)
    setErrors(result.errors)
    setAdded(0)
    setProgress(null)
    if (result.accepted.length) upload.mutate(result.accepted)
  }

  if (mockMode) return <Button asChild><a href={liveWorkspaceUrl}>Upload PDFs in the live workspace</a></Button>

  return <div className="upload-wrap">
    <input ref={input} type="file" hidden multiple accept=".pdf,application/pdf" aria-label="Choose PDF files" onChange={(event) => {
      handleFiles(Array.from(event.target.files ?? []))
      event.target.value = ''
    }} />
    <div className={'dropzone' + (dragging ? ' dragging' : '') + (compact ? ' compact' : '')}
      onDragOver={(event) => { event.preventDefault(); setDragging(true) }}
      onDragLeave={(event) => { if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setDragging(false) }}
      onDrop={(event) => { event.preventDefault(); setDragging(false); handleFiles(Array.from(event.dataTransfer.files)) }}>
      <span className="feature-icon lavender"><CloudUpload size={22} /></span>
      <div><strong>Drop PDF files here</strong><p>Multiple PDF files supported</p></div>
      <Button variant="outline" onClick={() => input.current?.click()} disabled={upload.isPending}><FileUp size={16} /> Browse files</Button>
      {upload.isPending && <div className="upload-progress" role="status">
        <LoaderCircle size={16} className="spinner" />
        {progress === null ? 'Uploading files…' : progress === 100 ? 'Processing files…' : 'Uploading · ' + progress + '%'}
        {progress !== null && progress < 100 && <progress value={progress} max={100} aria-label="File upload progress" />}
      </div>}
    </div>
    {added > 0 && <div className="upload-success" role="status"><CheckCircle2 size={17} /> {added} {added === 1 ? 'paper selected' : 'papers selected'} for analysis. <Link to="/analysis" className="inline-link">Continue to analysis</Link></div>}
    {errors.length > 0 && <Notice error><ul>{errors.map((error, index) => <li key={index}>{error}</li>)}</ul></Notice>}
  </div>
}

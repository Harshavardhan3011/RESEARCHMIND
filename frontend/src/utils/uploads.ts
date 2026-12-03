export function validateFiles(files: File[]) {
  const accepted: File[] = []
  const errors: string[] = []
  for (const file of files) {
    if (!/\.pdf$/i.test(file.name) || (file.type && file.type !== 'application/pdf' && file.type !== 'application/octet-stream')) {
      errors.push(file.name + ' must be a PDF.')
    } else if (!file.size) {
      errors.push(file.name + ' is empty.')
    } else {
      accepted.push(file)
    }
  }
  return { accepted, errors }
}

export function uploadError(value: unknown): string {
  if (typeof value === 'string') return value
  if (value && typeof value === 'object') {
    const error = value as Record<string, unknown>
    const file = error.filename ?? error.file_name ?? error.file
    const detail = error.detail ?? error.message ?? error.error
    if (typeof detail === 'string') return (typeof file === 'string' ? file + ' — ' : '') + detail
  }
  return 'The API could not process one of the files.'
}

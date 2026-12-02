import type { ReactNode } from 'react'
import { AlertCircle, Inbox } from 'lucide-react'
import { Button } from './button'

export function Notice({ children, error = false, retry }: { children: ReactNode; error?: boolean; retry?: () => void }) {
  return <div className={error ? 'notice notice-error' : 'notice'} role={error ? 'alert' : 'status'}>
    <AlertCircle size={17} /><div>{children}</div>
    {retry && <Button variant="outline" onClick={retry}>Retry</Button>}
  </div>
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return <div className="empty"><span className="feature-icon lavender"><Inbox size={22} /></span><h3>{title}</h3>{children}</div>
}

export function Skeleton() {
  return <div className="skeleton-stack" role="status" aria-label="Loading"><span /><span /><span /></div>
}

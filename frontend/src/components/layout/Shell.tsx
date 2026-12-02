import { Suspense, useEffect, useLayoutEffect, useRef, useState, type FormEvent } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ArrowUpRight, BookOpen, CheckCircle2, ChevronDown, ChevronRight, CircleHelp, FlaskConical, GitCompareArrows, LayoutDashboard, Lightbulb, Menu, Moon, Orbit, PanelLeftClose, Search, Sun, X } from 'lucide-react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { health, mockMode } from '../../services/api'
import { useWorkspace } from '../../stores/workspace'
import { Button } from '../ui/button'
import { Skeleton } from '../ui/states'

const navigation = [
  { path: '/workspace', label: 'Workspace', icon: LayoutDashboard },
  { path: '/explore', label: 'Explore papers', icon: Search },
  { path: '/library', label: 'Paper library', icon: BookOpen },
  { path: '/analysis', label: 'AI analysis', icon: FlaskConical },
  { path: '/comparison', label: 'Comparison', icon: GitCompareArrows },
  { path: '/insights', label: 'Research insights', icon: Lightbulb },
]

export function Shell() {
  const [collapsed, setCollapsed] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)
  const [search, setSearch] = useState('')
  const [help, setHelp] = useState(false)
  const dialog = useRef<HTMLDialogElement>(null)
  const input = useRef<HTMLInputElement>(null)
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const theme = useWorkspace((state) => state.theme)
  const toggleTheme = useWorkspace((state) => state.toggleTheme)
  const toast = useWorkspace((state) => state.toast)
  const dismissToast = useWorkspace((state) => state.dismissToast)
  const apiHealth = useQuery({ queryKey: ['health'], queryFn: ({ signal }) => health(signal), staleTime: 30_000, retry: false })
  const label = navigation.find((entry) => entry.path === pathname)?.label ?? 'Overview'

  useEffect(() => { document.documentElement.dataset.theme = theme }, [theme])
  useLayoutEffect(() => { window.scrollTo(0, 0) }, [pathname])
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault()
        input.current?.focus()
      }
      if (event.key === 'Escape') setMobileOpen(false)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])
  useEffect(() => {
    if (help) dialog.current?.showModal()
    else dialog.current?.close()
  }, [help])
  useEffect(() => {
    if (!toast) return
    const timer = window.setTimeout(dismissToast, 4500)
    return () => window.clearTimeout(timer)
  }, [toast, dismissToast])

  function submitSearch(event: FormEvent) {
    event.preventDefault()
    if (search.trim()) navigate('/explore?q=' + encodeURIComponent(search.trim()))
  }

  return <div className={'app-shell' + (collapsed ? ' sidebar-collapsed' : '')}>
    <a className="skip-link" href="#main-content">Skip to content</a>
    {mobileOpen && <button className="mobile-scrim" type="button" aria-label="Close navigation" onClick={() => setMobileOpen(false)} />}
    <aside className={'sidebar' + (mobileOpen ? ' mobile-open' : '')} aria-label="Main navigation">
      <Link className="brand" to="/" onClick={() => setMobileOpen(false)} aria-label="RESEARCHMIND home">
        <span className="brand-mark"><Orbit size={23} strokeWidth={1.75} /></span>
        <span className="brand-copy"><strong>RESEARCH<span>MIND</span></strong><small>Research intelligence</small></span>
      </Link>
      <nav className="sidebar-content" aria-label="Workspace pages">
        <div className="nav-group"><p className="nav-caption">RESEARCH</p>
          {navigation.slice(0, 3).map(({ icon: Icon, label: item, path }) => <NavLink key={path} to={path} onClick={() => setMobileOpen(false)} aria-label={item} title={item}><Icon size={18} /><span>{item}</span></NavLink>)}
        </div>
        <div className="nav-group"><p className="nav-caption">INTELLIGENCE</p>
          {navigation.slice(3).map(({ icon: Icon, label: item, path }) => <NavLink key={path} to={path} onClick={() => setMobileOpen(false)} aria-label={item} title={item}><Icon size={18} /><span>{item}</span></NavLink>)}
        </div>
      </nav>
      <div className="sidebar-bottom">
        <button className="sidebar-help" type="button" onClick={() => { setHelp(true); setMobileOpen(false) }} title="Help & workflow"><CircleHelp size={18} /><span>Help & workflow</span><ArrowUpRight className="help-arrow" size={15} /></button>
        <div className="sidebar-divider" />
        <button className="collapse-trigger" type="button" onClick={() => setCollapsed((value) => !value)} aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}><PanelLeftClose size={19} /><span>Collapse sidebar</span></button>
      </div>
    </aside>
    <div className="app-main">
      <header className="topbar">
        <div className="breadcrumbs">
          <Button className="mobile-menu" variant="icon" aria-label="Open navigation" aria-expanded={mobileOpen} onClick={() => setMobileOpen(true)}><Menu size={20} /></Button>
          <Link to="/">ResearchMind</Link><ChevronRight size={14} /><span>{label}</span>
        </div>
        <div className="topbar-actions">
          <form className="global-search" onSubmit={submitSearch}><Search size={16} /><input ref={input} aria-label="Global paper search" placeholder="Search papers or topics" value={search} onChange={(event) => setSearch(event.target.value)} /><kbd>Ctrl K</kbd></form>
          <span className={'mode-badge' + (mockMode ? ' mock' : '')} title={mockMode ? 'Illustrative fixture data' : apiHealth.data?.status === 'ok' ? 'API connected' : apiHealth.isPending ? 'Checking API' : 'API unavailable'}><i />{mockMode ? 'Fixture mode' : apiHealth.data?.status === 'ok' ? 'Live API' : apiHealth.isPending ? 'Connecting' : 'API offline'}</span>
          <Button aria-label={theme === 'light' ? 'Switch to dark mode' : 'Switch to light mode'} variant="icon" onClick={toggleTheme}>{theme === 'light' ? <Moon size={18} /> : <Sun size={18} />}</Button>
        </div>
      </header>
      <main className="content" id="main-content"><Suspense fallback={<Skeleton />}><Outlet /></Suspense></main>
    </div>
    <dialog className="help-dialog panel" ref={dialog} onClose={() => setHelp(false)} onCancel={() => setHelp(false)}>
      <div className="section-heading"><h2>Research workflow</h2><Button variant="ghost" onClick={() => setHelp(false)}>Close <ChevronDown size={16} /></Button></div>
      <ol><li>Enter your topic or explore papers by keyword.</li><li>Upload PDFs and select papers with extractable full text.</li><li>Run analysis for summaries, comparisons, and cited research gaps.</li></ol>
      {mockMode && <p>This preview uses synthetic papers from the shared fixtures.</p>}
    </dialog>
    {toast && <div className="panel toast no-print"><div role="status"><CheckCircle2 size={18} />{toast}</div><Button variant="icon" aria-label="Dismiss notification" onClick={dismissToast}><X size={17} /></Button></div>}
  </div>
}

import { lazy } from 'react'
import { Link, Route, Routes } from 'react-router-dom'
import { Shell } from './components/layout/Shell'
import { Empty } from './components/ui/states'
import { Workspace } from './pages/Workspace'

const AnalysisPage = lazy(() => import('./pages/Analysis').then(({ AnalysisPage }) => ({ default: AnalysisPage })))
const Comparison = lazy(() => import('./pages/Comparison').then(({ Comparison }) => ({ default: Comparison })))
const Explore = lazy(() => import('./pages/Explore').then(({ Explore }) => ({ default: Explore })))
const Insights = lazy(() => import('./pages/Insights').then(({ Insights }) => ({ default: Insights })))
const Landing = lazy(() => import('./pages/Landing').then(({ Landing }) => ({ default: Landing })))
const Library = lazy(() => import('./pages/Library').then(({ Library }) => ({ default: Library })))

export function App() {
  return <Routes><Route element={<Shell />}>
    <Route index element={<Landing />} />
    <Route path="workspace" element={<Workspace />} />
    <Route path="explore" element={<Explore />} />
    <Route path="library" element={<Library />} />
    <Route path="analysis" element={<AnalysisPage />} />
    <Route path="comparison" element={<Comparison />} />
    <Route path="insights" element={<Insights />} />
    <Route path="*" element={<Empty title="Page not found"><Link className="inline-link" to="/workspace">Back to workspace</Link></Empty>} />
  </Route></Routes>
}

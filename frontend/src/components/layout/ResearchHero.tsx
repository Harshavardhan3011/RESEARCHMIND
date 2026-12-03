import type { ReactNode } from 'react'
import { FileText, Orbit, Sparkles } from 'lucide-react'
import { motion, useReducedMotion } from 'motion/react'

export function ResearchHero({ title, description, children }: { title: string; description: string; children: ReactNode }) {
  const reducedMotion = useReducedMotion()
  return <section className="research-hero">
    <div className="hero-copy">
      <span className="hero-caption"><Sparkles size={14} /> EVIDENCE-FIRST RESEARCH</span>
      <h2>{title}</h2><p>{description}</p><div className="hero-actions">{children}</div>
    </div>
    <motion.div className="hero-visual" aria-hidden="true" initial={reducedMotion ? false : { opacity: .65, x: 10 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: .6 }}>
      <div className="hero-stars" />
      <div className="hero-orbit orbit-large" /><div className="hero-orbit orbit-medium" /><div className="hero-orbit orbit-small" />
      <div className="hero-node node-a" /><div className="hero-node node-b" /><div className="hero-node node-c" />
      <div className="hero-document doc-a"><FileText size={22} strokeWidth={1.4} /><i /><i /></div>
      <div className="hero-document doc-b"><FileText size={25} strokeWidth={1.4} /><i /><i /></div>
      <div className="hero-core"><Orbit size={42} strokeWidth={1.3} /></div>
    </motion.div>
  </section>
}

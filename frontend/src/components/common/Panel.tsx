import type { ReactNode } from 'react'

interface PanelProps {
  children: ReactNode
  className?: string
}

export function Panel({ children, className = '' }: PanelProps) {
  return (
    <section className={`rounded border border-[#2C313A] bg-[#1C2635] ${className}`}>
      {children}
    </section>
  )
}

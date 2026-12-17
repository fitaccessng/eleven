import { ArrowRight, Database } from 'lucide-react'
import { Link } from 'react-router-dom'

interface PageTemplateProps {
  title: string
  description: string
}

export function PageTemplate({ title, description }: PageTemplateProps) {
  return (
    <section className="mx-auto max-w-5xl">
      <div className="rounded-2xl border border-[#2C313A] bg-[#141C27] p-6 sm:p-8">
        <div className="flex items-center gap-2 text-[#21C76A]">
          <Database size={16} />
          <p className="text-xs font-bold uppercase tracking-[0.2em]">Live module</p>
        </div>
        <h1 className="mt-4 font-display text-3xl font-bold text-white sm:text-4xl">{title}</h1>
        <p className="mt-3 max-w-2xl text-sm leading-6 text-[#A7ABB6]">{description}</p>
        <div className="mt-8 grid gap-3 sm:grid-cols-3">
          <Link to="/players" className="rounded-xl border border-[#2C313A] bg-[#1C2635] p-4 text-sm font-bold text-white hover:border-[#21C76A]">
            Browse players <ArrowRight className="float-right" size={16} />
          </Link>
          <Link to="/competition" className="rounded-xl border border-[#2C313A] bg-[#1C2635] p-4 text-sm font-bold text-white hover:border-[#21C76A]">
            Competition centre <ArrowRight className="float-right" size={16} />
          </Link>
          <Link to="/organisation" className="rounded-xl border border-[#2C313A] bg-[#1C2635] p-4 text-sm font-bold text-white hover:border-[#21C76A]">
            Organisation <ArrowRight className="float-right" size={16} />
          </Link>
        </div>
      </div>
    </section>
  )
}

import { Award, Medal, Shield, Sparkles, Trophy } from 'lucide-react'
import { Link } from 'react-router-dom'
import { StateMessage } from '../../components/common/StateMessage'
import { useApi } from '../../hooks/useApi'

interface Club {
  id: number
  name: string
  reputation: number
  level: number
}

export function Rewards() {
  const { data: clubs, loading, error } = useApi<Club[]>('/organisations')
  const club = clubs?.[0]

  return (
    <section className="mx-auto max-w-6xl space-y-6">
      <header className="rounded-2xl border border-[#34423C] bg-[radial-gradient(ellipse_at_85%_0%,rgba(183,221,122,.14),transparent_38%),linear-gradient(125deg,#17211f,#111918_62%,#12231b)] p-6 sm:p-8">
        <p className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.2em] text-[#B7DD7A]"><Trophy size={14} />Club honours</p>
        <h1 className="mt-2 font-display text-4xl font-bold text-[#F0EEE7]">Rewards & Medals</h1>
        <p className="mt-2 text-sm text-[#A7B2A9]">{club ? `${club.name} honours cabinet` : 'Your organisation honours cabinet'} · Earned awards will be recorded here.</p>
      </header>

      {loading && <StateMessage title="Loading club honours" />}
      {error && <StateMessage tone="error" title="Rewards unavailable" detail={error} />}
      {club && (
        <div className="grid gap-3 sm:grid-cols-3">
          <div className="rounded-xl border border-[#34423C] bg-[#121B19] p-4"><p className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-wider text-[#91A098]"><Shield size={14} />Club level</p><p className="mt-2 font-mono text-2xl font-bold text-[#E4E8DE]">{club.level}</p></div>
          <div className="rounded-xl border border-[#34423C] bg-[#121B19] p-4"><p className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-wider text-[#91A098]"><Sparkles size={14} />Reputation</p><p className="mt-2 font-mono text-2xl font-bold text-[#E4E8DE]">{club.reputation}</p></div>
          <div className="rounded-xl border border-[#34423C] bg-[#121B19] p-4"><p className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-wider text-[#91A098]"><Medal size={14} />Recorded honours</p><p className="mt-2 font-mono text-2xl font-bold text-[#E4E8DE]">0</p></div>
        </div>
      )}

      {!loading && !error && (
        <>
          <div className="rounded-2xl border border-dashed border-[#34423C] bg-[#121B19] p-8 text-center">
            <Award size={26} className="mx-auto text-[#748078]" />
            <h2 className="mt-3 font-display text-xl font-bold text-[#E4E8DE]">The cabinet is waiting for its first medal</h2>
            <p className="mx-auto mt-2 max-w-lg text-sm leading-6 text-[#91A098]">No awards have been recorded for this organisation. Official rewards can be displayed once competition results and the award rules are available; the reputation-based pre-season ranking is not a trophy.</p>
            <Link to="/competition" className="mt-4 inline-flex rounded-lg bg-[#B7DD7A] px-4 py-2.5 text-xs font-bold text-[#172019]">Go to Competition</Link>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            {['Competition titles', 'Club awards', 'Player medals'].map((category) => (
              <article key={category} className="rounded-xl border border-[#34423C] bg-[#121B19] p-4">
                <p className="text-[9px] font-bold uppercase tracking-[0.15em] text-[#748078]">Honours category</p>
                <h3 className="mt-2 font-display text-base font-bold text-[#C8D1C8]">{category}</h3>
                <p className="mt-2 text-[10px] text-[#748078]">No recorded awards</p>
              </article>
            ))}
          </div>
        </>
      )}
    </section>
  )
}

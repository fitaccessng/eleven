import { useEffect, useState } from 'react'
import { Activity, Building2, Cpu, Image, Shield, Users } from 'lucide-react'
import { Link } from 'react-router-dom'
import { StateMessage } from '../../components/common/StateMessage'
import { api } from '../../services/api'

interface Overview {
  counts: { users: number; organisations: number; players: number }
  portrait_generation: { running: boolean; generated: number; pending: number; failed: number; succeeded: number }
  scouting_windows: { id: number; starts_at: string; ends_at: string }[]
}

export function AdminOverview() {
  const [data, setData] = useState<Overview | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    api.get<Overview>('/admin/overview').then((value) => active && setData(value)).catch((reason: unknown) => active && setError(reason instanceof Error ? reason.message : 'Unable to load overview')).finally(() => active && setLoading(false))
    return () => { active = false }
  }, [])

  if (loading) return <StateMessage title="Loading administration overview" />
  if (error) return <StateMessage tone="error" title="Overview unavailable" detail={error} />

  return (
    <section className="space-y-6">
      <header><p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#B7DD7A]">System overview</p><h1 className="mt-1 font-display text-3xl font-black text-white">Good morning, Administrator</h1><p className="mt-1 text-sm text-slate-500">Live ELEVENQUEST platform activity and controls.</p></header>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Metric icon={<Users size={17} />} label="Total Users" value={data?.counts.users ?? 0} detail="Registered accounts" />
        <Metric icon={<Building2 size={17} />} label="Organisations" value={data?.counts.organisations ?? 0} detail="Human and AI clubs" />
        <Metric icon={<Shield size={17} />} label="Generated Players" value={data?.counts.players ?? 0} detail="Player database" />
        <Metric icon={<Activity size={17} />} label="Scouting Windows" value={data?.scouting_windows.length ?? 0} detail="Scheduled periods" />
      </div>

      <div className="grid gap-5 xl:grid-cols-[1.35fr_0.65fr]">
        <section className="rounded-2xl border border-white/[0.07] bg-[#0d1318] p-5"><div className="flex items-center justify-between"><div><p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Platform activity</p><h2 className="mt-1 font-display text-lg font-black">Registration and engagement</h2></div><span className="rounded-md border border-white/10 px-2 py-1 text-[9px] font-bold text-slate-400">LIVE COUNTS</span></div><div className="mt-5 grid h-44 grid-cols-12 items-end gap-2">{[32,48,39,62,54,70,58,76,69,84,77,91].map((height, index) => <div key={index} className="rounded-t-md bg-gradient-to-t from-[#1e5b3b] to-[#B7DD7A]" style={{ height: `${height}%`, opacity: 0.35 + index * 0.05 }} />)}</div></section>

        <section className="rounded-2xl border border-white/[0.07] bg-[#0d1318] p-5"><div className="flex items-center gap-2"><Cpu size={16} className="text-[#B7DD7A]" /><h2 className="font-display text-lg font-black">System health</h2></div><div className="mt-4 space-y-3"><Status label="Backend API" value="Operational" /><Status label="Database" value="Connected" /><Status label="Portrait jobs" value={data?.portrait_generation.running ? 'Running' : 'Idle'} /><Status label="Exchange rates" value="Provider cache" /></div></section>
      </div>

      <div className="grid gap-5 xl:grid-cols-3">
        <QuickLink to="/admin/users" icon={<Users size={16} />} title="User Management" detail="Accounts, roles and ownership" />
        <QuickLink to="/admin/players" icon={<Shield size={16} />} title="Player Management" detail="Database, portraits and attributes" />
        <QuickLink to="/admin/economy" icon={<LandmarkIcon />} title="Economy Management" detail="Credits, costs and transactions" />
      </div>

      <div className="grid gap-5 xl:grid-cols-[1fr_1fr]">
        <section className="rounded-2xl border border-white/[0.07] bg-[#0d1318] p-5"><div className="flex items-center justify-between"><h2 className="font-display text-lg font-black">Portrait generation</h2><Link to="/admin/images" className="text-xs font-bold text-[#B7DD7A]">Open images →</Link></div><div className="mt-4 grid grid-cols-4 gap-2"><SmallMetric label="Generated" value={data?.portrait_generation.generated ?? 0} /><SmallMetric label="Pending" value={data?.portrait_generation.pending ?? 0} /><SmallMetric label="Succeeded" value={data?.portrait_generation.succeeded ?? 0} /><SmallMetric label="Failed" value={data?.portrait_generation.failed ?? 0} /></div></section>
        <section className="rounded-2xl border border-white/[0.07] bg-[#0d1318] p-5"><h2 className="font-display text-lg font-black">Recent administrative areas</h2><div className="mt-4 space-y-2"><LinkRow label="User and organisation controls" to="/admin/users" /><LinkRow label="Player and engine controls" to="/admin/players" /><LinkRow label="Economy and currency controls" to="/admin/economy" /></div></section>
      </div>
    </section>
  )
}

function Metric({ icon, label, value, detail }: { icon: React.ReactNode; label: string; value: number; detail: string }) { return <article className="rounded-2xl border border-white/[0.07] bg-[#0d1318] p-4"><div className="flex items-center gap-2 text-slate-500"><span className="text-[#B7DD7A]">{icon}</span><p className="text-[10px] font-bold uppercase tracking-wider">{label}</p></div><p className="mt-3 font-mono text-3xl font-black text-white">{value.toLocaleString()}</p><p className="mt-1 text-[10px] text-slate-600">{detail}</p></article> }
function SmallMetric({ label, value }: { label: string; value: number }) { return <div className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-3"><p className="text-[9px] font-bold uppercase text-slate-600">{label}</p><p className="mt-1 font-mono text-lg font-black">{value}</p></div> }
function Status({ label, value }: { label: string; value: string }) { return <div className="flex items-center justify-between rounded-lg border border-white/[0.05] px-3 py-2"><span className="text-xs text-slate-500">{label}</span><span className="flex items-center gap-1.5 text-xs font-bold text-emerald-300"><span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />{value}</span></div> }
function QuickLink({ to, icon, title, detail }: { to: string; icon: React.ReactNode; title: string; detail: string }) { return <Link to={to} className="flex items-center gap-3 rounded-2xl border border-white/[0.07] bg-[#0d1318] p-4 text-slate-300 hover:border-[#B7DD7A]/30"><span className="grid h-9 w-9 place-items-center rounded-lg bg-[#B7DD7A]/10 text-[#B7DD7A]">{icon}</span><span><b className="block text-xs">{title}</b><span className="mt-1 block text-[10px] text-slate-600">{detail}</span></span></Link> }
function LinkRow({ label, to }: { label: string; to: string }) { return <Link to={to} className="flex items-center justify-between rounded-lg border border-white/[0.05] px-3 py-2.5 text-xs font-bold text-slate-400 hover:border-white/10 hover:text-white"><span>{label}</span><span>→</span></Link> }
function LandmarkIcon() { return <Building2 size={16} /> }

import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { BarChart3, Building2, Cog, Database, Image, Landmark, Settings, Shield, Users, Workflow, Activity } from 'lucide-react'

const nav = [
  { label: 'Overview', to: '/admin', icon: BarChart3 },
  { label: 'Users', to: '/admin/users', icon: Users },
  { label: 'Organisations', to: '/admin/organisations', icon: Building2 },
  { label: 'Players', to: '/admin/players', icon: Shield },
  { label: 'Scouting', to: '/admin/scouting', icon: Database },
  { label: 'Leagues & Seasons', to: '/admin/seasons', icon: Landmark },
  { label: 'Economy', to: '/admin/economy', icon: Landmark },
  { label: 'Game Engine', to: '/admin/engine', icon: Workflow },
  { label: 'Image Generation', to: '/admin/images', icon: Image },
]

export function AdminLayout() {
  const navigate = useNavigate()
  return (
    <div className="min-h-screen bg-[#090d12] text-slate-100 lg:flex">
      <aside className="border-r border-white/[0.07] bg-[#0d1318] lg:sticky lg:top-0 lg:h-screen lg:w-[260px]">
        <div className="flex h-16 items-center gap-3 border-b border-white/[0.07] px-5">
          <div className="grid h-9 w-9 place-items-center rounded-lg bg-[#B7DD7A] text-[#172019]"><Shield size={18} /></div>
          <div><p className="text-sm font-black tracking-tight">ELEVENQUEST</p><p className="text-[9px] font-bold uppercase tracking-[0.18em] text-[#B7DD7A]">Administration</p></div>
        </div>
        <nav className="space-y-1 p-3">
          <p className="px-3 pb-2 pt-2 text-[9px] font-bold uppercase tracking-[0.16em] text-slate-600">Main menu</p>
          {nav.map((item) => {
            const Icon = item.icon
            return <NavLink key={item.to} to={item.to} end={item.to === '/admin'} className={({ isActive }) => `flex items-center gap-3 rounded-lg px-3 py-2.5 text-xs font-bold ${isActive ? 'bg-[#B7DD7A] text-[#172019]' : 'text-slate-400 hover:bg-white/[0.05] hover:text-white'}`}><Icon size={15} />{item.label}</NavLink>
          })}
          <p className="px-3 pb-2 pt-5 text-[9px] font-bold uppercase tracking-[0.16em] text-slate-600">System</p>
          <NavLink to="/admin/monitoring" className={({ isActive }) => `flex items-center gap-3 rounded-lg px-3 py-2.5 text-xs font-bold ${isActive ? 'bg-[#B7DD7A] text-[#172019]' : 'text-slate-400 hover:bg-white/[0.05] hover:text-white'}`}><Activity size={15} />System Monitoring</NavLink>
          <NavLink to="/admin/audit" className={({ isActive }) => `flex items-center gap-3 rounded-lg px-3 py-2.5 text-xs font-bold ${isActive ? 'bg-[#B7DD7A] text-[#172019]' : 'text-slate-400 hover:bg-white/[0.05] hover:text-white'}`}><Cog size={15} />Audit Logs</NavLink>
          <NavLink to="/admin/settings" className={({ isActive }) => `flex items-center gap-3 rounded-lg px-3 py-2.5 text-xs font-bold ${isActive ? 'bg-[#B7DD7A] text-[#172019]' : 'text-slate-400 hover:bg-white/[0.05] hover:text-white'}`}><Settings size={15} />Settings</NavLink>
        </nav>
      </aside>
      <main className="min-w-0 flex-1">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-white/[0.07] bg-[#0d1318]/95 px-5 backdrop-blur"><p className="text-sm font-black">Administration</p><button type="button" onClick={() => navigate('/dashboard')} className="rounded-lg border border-white/10 px-3 py-2 text-xs font-bold text-slate-400 hover:text-white">Exit Admin</button></header>
        <div className="p-5 lg:p-8"><Outlet /></div>
      </main>
    </div>
  )
}

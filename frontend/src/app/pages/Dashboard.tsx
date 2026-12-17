import { ArrowUpRight, MapPin, Shield, Sparkles, Users } from 'lucide-react'
import { Link } from 'react-router-dom'
import { PlayerPortrait } from '../../components/common/PlayerPortrait'
import { useApi } from '../../hooks/useApi'
import { Panel } from '../../components/common/Panel'
import { StateMessage } from '../../components/common/StateMessage'
import { ClubCrest } from '../../components/common/ClubCrest'

interface DashboardSummary {
  club: {
    id: number
    name: string
    level: number
    reputation: number
    scout_credits: number
    city: string | null
    country: string | null
    crest_data: string | null
    crest_style: string
  } | null
    next_match: {
      id: number
      opponent_name: string
      kickoff_at: string
    } | null
  talent_pool_size: number
  squad_size: number
  position_counts: { position: string; count: number }[]
  age_distribution: { age: number; count: number }[]
  top_prospects: {
    id: number
    name: string
    age: number
    nationality: string
    position: string
    current_ability: number
    estimated_potential: number
    portrait_url: string | null
  }[]
}

export function Dashboard() {
  const { data, loading, error } = useApi<DashboardSummary>('/dashboard')
  const maxPositionCount = Math.max(1, ...(data?.position_counts.map((item) => item.count) ?? [1]))
  const maxAgeCount = Math.max(1, ...(data?.age_distribution.map((item) => item.count) ?? [1]))

  return (
    <div className="mx-auto max-w-[1320px] space-y-6">
      <section className="relative overflow-hidden rounded-2xl border border-[#263747] bg-[radial-gradient(ellipse_at_80%_0%,rgba(33,199,106,.18),transparent_36%),linear-gradient(120deg,#172231,#101821_62%,#12251b)] p-6 sm:p-8">
        <div className="absolute -right-10 -top-20 h-64 w-64 rounded-full border border-white/5" />
        <div className="absolute -right-1 -top-11 h-44 w-44 rounded-full border border-white/5" />
        <div className="relative flex flex-wrap items-center justify-between gap-6">
          <div className="flex items-center gap-4">
            <ClubCrest style={data?.club?.crest_style ?? 'shield-green'} image={data?.club?.crest_data} />
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#21C76A]">Club control room</p>
              <h2 className="mt-1 font-display text-3xl font-bold leading-tight">{data?.club?.name ?? 'Your club'}</h2>
              <p className="mt-2 flex items-center gap-1.5 text-sm text-[#A7ABB6]">
                <MapPin size={14} /> {data?.club?.city || data?.club?.country ? [data.club.city, data.club.country].filter(Boolean).join(', ') : 'Set your club location'}
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link to="/players" className="rounded-lg bg-[#21C76A] px-4 py-2.5 text-sm font-bold text-[#00210C] hover:bg-[#35d97d]">Scout talent</Link>
            <Link to="/organisation" className="rounded-lg border border-white/15 bg-white/5 px-4 py-2.5 text-sm font-bold text-white hover:bg-white/10">Club profile</Link>
          </div>
        </div>
      </section>

      {loading && <StateMessage title="Loading live club data" />}
      {error && <StateMessage tone="error" title="Dashboard data unavailable" detail={error} />}

      <section className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Metric label="Talent pool" value={data?.talent_pool_size.toLocaleString() ?? '0'} detail="Players available to scout" icon={<Users size={18} />} />
        <Metric label="Squad players" value={data?.squad_size.toLocaleString() ?? '0'} detail="Currently assigned to your club" icon={<Shield size={18} />} />
        <Metric label="Scout credits" value={data?.club?.scout_credits.toLocaleString() ?? '0'} detail="Club balance" icon={<Sparkles size={18} />} accent />
        <Metric label="Club reputation" value={data?.club?.reputation.toLocaleString() ?? '0'} detail={`Level ${data?.club?.level ?? 0}`} icon={<ArrowUpRight size={18} />} />
      </section>

      <section className="grid gap-5 xl:grid-cols-[1.05fr_1.5fr]">
        <Panel className="p-5">
          <div className="flex items-center justify-between">
            <div><p className="text-xs font-bold uppercase tracking-[0.16em] text-[#21C76A]">Recruitment radar</p><h3 className="mt-1 text-xl font-bold">Positions in the pool</h3></div>
            <Link to="/players" className="text-xs font-bold text-[#21C76A]">Explore</Link>
          </div>
          <div className="mt-5 space-y-3">
            {data?.position_counts.map(({ position, count }) => (
              <div key={position} className="grid grid-cols-[42px_1fr_42px] items-center gap-3 text-sm">
                <span className="font-mono font-bold text-white">{position}</span>
                <div className="h-2 overflow-hidden rounded-full bg-[#0B1018]">
                  <div className="h-full rounded-full bg-gradient-to-r from-[#168949] to-[#39e080]" style={{ width: `${Math.max(3, count / maxPositionCount * 100)}%` }} />
                </div>
                <span className="text-right font-mono text-[#A7ABB6]">{count}</span>
              </div>
            ))}
            {!loading && !data?.position_counts.length && <p className="text-sm text-[#A7ABB6]">No player position records available.</p>}
          </div>
        </Panel>

        <Panel className="p-5">
          <div className="flex items-center justify-between">
            <div><p className="text-xs font-bold uppercase tracking-[0.16em] text-[#21C76A]">Scouting shortlist</p><h3 className="mt-1 text-xl font-bold">Emerging prospects</h3></div>
            <Link to="/players" className="text-xs font-bold text-[#21C76A]">View all players</Link>
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {data?.top_prospects.map((player) => (
              <Link to={`/players/${player.id}`} key={player.id} className="group overflow-hidden rounded-xl border border-[#2C313A] bg-[#101821] transition hover:-translate-y-0.5 hover:border-[#21C76A]/60">
                <div className="flex items-center gap-3 p-3">
                  <PlayerPortrait playerId={player.id} name={player.name} className="h-14 w-14 rounded-lg bg-[#1C2635] object-cover" />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-bold">{player.name}</p>
                    <p className="mt-1 text-xs text-[#A7ABB6]">{player.position} · {player.age} · {player.nationality}</p>
                  </div>
                </div>
                <div className="flex items-center justify-between border-t border-[#2C313A] px-3 py-2 text-xs">
                  <span className="text-[#A7ABB6]">Ability <b className="ml-1 text-white">{player.current_ability}</b></span>
                  <span className="text-[#A7ABB6]">Est. potential <b className="ml-1 text-[#21C76A]">{player.estimated_potential}</b></span>
                </div>
              </Link>
            ))}
          </div>
          {!loading && !data?.top_prospects.length && <p className="mt-4 text-sm text-[#A7ABB6]">No prospects are available yet.</p>}
        </Panel>
      </section>

      <section className="grid gap-5 xl:grid-cols-[1fr_1.5fr]">
        <Panel className="p-5">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#21C76A]">Development profile</p>
          <h3 className="mt-1 text-xl font-bold">Player ages</h3>
          <div className="mt-5 flex h-36 items-end gap-1.5">
            {data?.age_distribution.map(({ age, count }) => (
              <div key={age} className="group flex h-full flex-1 flex-col items-center justify-end gap-2">
                <div title={`${count} players aged ${age}`} className="w-full rounded-t-sm bg-gradient-to-t from-[#167744] to-[#43e586] transition-opacity group-hover:opacity-70" style={{ height: `${Math.max(3, count / maxAgeCount * 100)}%` }} />
                <span className="text-[10px] text-[#A7ABB6]">{age}</span>
              </div>
            ))}
          </div>
          <p className="mt-3 text-xs text-[#A7ABB6]">Age distribution across the full player pool.</p>
        </Panel>

        <Panel className="p-5">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#21C76A]">Club operations</p>
          <h3 className="mt-1 text-xl font-bold">Next moves</h3>
          <div className="mt-4 grid gap-3 sm:grid-cols-3">
            <ActionCard title="Recruit" detail="Find a player that fits your squad." to="/players" />
            <ActionCard title="Develop" detail="Set training and follow progression." to="/players/development" />
            <ActionCard title="Compete" detail="Review competitions and fixtures." to="/competition" />
          </div>
        </Panel>
      </section>
    </div>
  )
}

function Metric({ label, value, detail, icon, accent = false }: { label: string; value: string; detail: string; icon: React.ReactNode; accent?: boolean }) {
  return (
    <Panel className="p-4">
      <div className="flex items-center justify-between text-[#A7ABB6]"><span className="text-xs">{label}</span><span className={accent ? 'text-[#F4C542]' : 'text-[#21C76A]'}>{icon}</span></div>
      <p className={`mt-3 font-mono text-3xl font-bold ${accent ? 'text-[#F4C542]' : 'text-white'}`}>{value}</p>
      <p className="mt-1 text-xs text-[#A7ABB6]">{detail}</p>
    </Panel>
  )
}

function ActionCard({ title, detail, to }: { title: string; detail: string; to: string }) {
  return <Link to={to} className="rounded-xl border border-[#2C313A] bg-[#101821] p-4 transition hover:border-[#21C76A]/60">
    <p className="font-bold">{title}</p><p className="mt-2 text-xs leading-5 text-[#A7ABB6]">{detail}</p>
  </Link>
}

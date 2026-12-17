import { Link } from 'react-router-dom'
import { ArrowLeft, MapPin } from 'lucide-react'
import { StateMessage } from '../../components/common/StateMessage'
import { ClubCrest } from '../../components/common/ClubCrest'
import { useApi } from '../../hooks/useApi'

interface Standing {
  position: number
  id: number
  name: string
  played: number
  won: number
  drawn: number
  lost: number
  goals_for: number
  goals_against: number
  goal_difference: number
  points: number
  form: string[]
  reputation: number
  level: number
  player_count: number
  is_current_club: boolean
  crest_style: string
  crest_data: string | null
}

interface LeagueTableData {
  league_name: string | null
  city: string | null
  country: string | null
  standings_basis: string
  clubs: Standing[]
}

export function LeagueTable() {
  const { data, loading, error } = useApi<LeagueTableData>('/leagues/city/table')

  return (
    <section className="mx-auto max-w-6xl space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4 rounded-2xl border border-[#34423C] bg-[radial-gradient(ellipse_at_85%_0%,rgba(183,221,122,.14),transparent_38%),linear-gradient(125deg,#17211f,#111918_62%,#12231b)] p-6 sm:p-8">
        <div>
          <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#B7DD7A]">Local standings</p>
          <h1 className="mt-2 font-display text-4xl font-bold text-[#F0EEE7]">{data?.league_name ?? 'League Table'}</h1>
          <p className="mt-2 flex items-center gap-1.5 text-sm text-[#A7B2A9]"><MapPin size={14} />{[data?.city, data?.country].filter(Boolean).join(', ') || 'No city league location set'}</p>
        </div>
        <Link to="/competition/city" className="inline-flex items-center gap-2 rounded-lg border border-white/15 px-3 py-2 text-xs font-bold text-[#E4E8DE] hover:bg-white/5"><ArrowLeft size={14} /> City League</Link>
      </header>

      {loading && <StateMessage title="Loading league positions" />}
      {error && <StateMessage tone="error" title="League table unavailable" detail={error} />}
      {!loading && !error && data && data.clubs.length === 0 && (
        <div className="rounded-2xl border border-dashed border-[#34423C] bg-[#121B19] p-8 text-center text-sm text-[#91A098]">There are no clubs in this city league yet. Add a city and country to your organisation profile to join one.</div>
      )}
      {!loading && !error && data && data.clubs.length > 0 && (
        <div className="overflow-hidden rounded-2xl border border-[#34423C] bg-[#121B19]">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[860px] text-left">
              <thead><tr className="border-b border-white/[0.08] bg-white/[0.025] text-[9px] font-bold uppercase tracking-[0.15em] text-[#91A098]"><th className="px-3 py-3">Pos</th><th className="px-3 py-3">Club</th><th className="px-3 py-3">P</th><th className="px-3 py-3">W</th><th className="px-3 py-3">D</th><th className="px-3 py-3">L</th><th className="px-3 py-3">GF</th><th className="px-3 py-3">GA</th><th className="px-3 py-3">GD</th><th className="px-3 py-3">Pts</th><th className="px-3 py-3">Form</th></tr></thead>
              <tbody>{data.clubs.map((club) => (
                <tr key={club.id} className={`border-b border-white/[0.05] text-xs text-[#C8D1C8] last:border-0 ${club.is_current_club ? 'bg-[#B7DD7A]/[0.06]' : ''}`}>
                  <td className={`px-3 py-3 font-mono font-bold ${club.position <= 3 ? 'text-[#B7DD7A]' : 'text-[#91A098]'}`}>{String(club.position).padStart(2, '0')}</td>
                  <td className="px-3 py-3"><span className="flex min-w-48 items-center gap-2.5"><ClubCrest style={club.crest_style} image={club.crest_data} className="h-8 w-7 shrink-0" /><span><span className="block font-bold text-[#E4E8DE]">{club.name}</span>{club.is_current_club && <span className="mt-0.5 block text-[9px] font-bold uppercase tracking-wider text-[#B7DD7A]">Your club</span>}</span></span></td>
                  <td className="px-3 py-3">{club.played}</td><td className="px-3 py-3">{club.won}</td><td className="px-3 py-3">{club.drawn}</td><td className="px-3 py-3">{club.lost}</td>
                  <td className="px-3 py-3">{club.goals_for}</td><td className="px-3 py-3">{club.goals_against}</td>
                  <td className={`px-3 py-3 font-mono ${club.goal_difference > 0 ? 'text-[#B7DD7A]' : club.goal_difference < 0 ? 'text-red-300' : ''}`}>{club.goal_difference > 0 ? `+${club.goal_difference}` : club.goal_difference}</td>
                  <td className="px-3 py-3 font-mono font-black text-white">{club.points}</td><td className="px-3 py-3 font-mono text-[10px] tracking-wider text-[#B7DD7A]">{club.form.join(' ') || '—'}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  )
}

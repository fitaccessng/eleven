import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { MessageNotice } from '../../components/common/MessageModal'
import {
  Activity,
  Cpu,
  Image,
  Landmark,
  Play,
  RefreshCw,
  Search,
  X,
} from 'lucide-react'
import { useSearchParams } from 'react-router-dom'
import { api } from '../../services/api'
import {
  addLocalDays,
  formatScoutingDate,
  formatScoutingDuration,
  getLocalTimezoneLabel,
  toLocalDateTimeInput,
} from '../../services/date'

interface ScoutingActivity {
  id: number
  added_at: string
  user_email: string
  organisation_id: number | null
  organisation_name: string
  player_id: number
  player_name: string
  player_ability: number
}

interface AdminLeague {
  id: number
  name: string
  city: string
  country: string
  season: string
  status: string
  organisation_ids?: number[]
  clubs_enrolled?: number
  fixtures_generated?: number
  matches_per_club?: number
}

interface AdminOrganisation {
  id: number
  name: string
  city: string | null
  country: string | null
}

interface AdminFixture {
  id: number
  organisation_id: number
  away_organisation_id?: number | null
  home_club?: string
  away_club?: string
  opponent_name: string
  kickoff_at: string
  status: string
  home_score: number | null
  away_score: number | null
  league_id: number | null
}

interface LeagueStanding {
  position: number
  club_id: number
  club: string
  played: number
  won: number
  drawn: number
  lost: number
  goals_for: number
  goals_against: number
  goal_difference: number
  points: number
  form: string[]
}

interface TransferWindowData {
  is_open: boolean
  window: {
    id: number
    opens_at: string
    closes_at: string
    status: 'scheduled' | 'open' | 'closed'
  } | null
}

export function AdminScoutingLive() {
  const [data, setData] = useState<{
    watchlist_entries: number
    windows: { id: number; starts_at: string; ends_at: string; created_by: string }[]
    activity: ScoutingActivity[]
  } | null>(null)
  const [opensAt, setOpensAt] = useState(() => {
    const now = new Date()
    now.setSeconds(0, 0)
    return toLocalDateTimeInput(now)
  })
  const [closesAt, setClosesAt] = useState(() => {
    const closes = addLocalDays(new Date(), 7)
    closes.setSeconds(0, 0)
    return toLocalDateTimeInput(closes)
  })
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  async function refresh() {
    try {
      setData(await api.get<typeof data>('/admin/scouting'))
      setError('')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to load scouting data')
    }
  }

  useEffect(() => { void refresh() }, [])

  async function openWindow(event: FormEvent) {
    event.preventDefault()
    setError('')
    setNotice('')
    const opens = new Date(opensAt)
    const closes = new Date(closesAt)
    if (!opensAt || !closesAt || closes <= opens) {
      setError('Choose a closing time later than the opening time.')
      return
    }
    try {
      await api.post('/scouting/windows', {
        starts_at: opens.toISOString(),
        ends_at: closes.toISOString(),
      })
      setNotice('Scouting window scheduled.')
      setOpensAt('')
      setClosesAt('')
      await refresh()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to open scouting window')
    }
  }

  async function closeWindow(id: number) {
    setError('')
    setNotice('')
    try {
      await api.delete(`/scouting/windows/${id}`)
      setNotice('Scouting window closed.')
      await refresh()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to close scouting window')
    }
  }

  return (
    <section className="space-y-5">
      <Header title="Scouting Management" detail="Manage discovery periods and review activity by club and player." icon={<Search size={18} />} />
      <div className="grid gap-3 sm:grid-cols-2">
        <SmallMetric label="Watchlist entries" value={data?.watchlist_entries ?? 0} />
        <SmallMetric label="Scheduled windows" value={data?.windows.length ?? 0} />
      </div>
      <form onSubmit={openWindow} className="rounded-2xl border border-white/[0.07] bg-[#0d1318] p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-[9px] font-bold uppercase tracking-[0.18em] text-[#B7DD7A]">Discovery period</p>
            <h2 className="mt-1 font-display text-lg font-black">Schedule scouting window</h2>
          </div>
          <span className="rounded-md border border-white/[0.08] bg-white/[0.03] px-2.5 py-1.5 text-[10px] font-bold text-slate-400">{getLocalTimezoneLabel()}</span>
        </div>
        <div className="mt-4 grid gap-3 md:grid-cols-[1fr_28px_1fr] md:items-end">
          <label className="text-xs font-bold text-slate-400">Opens
            <input required type="datetime-local" value={opensAt} onChange={(event) => setOpensAt(event.target.value)} className="mt-2 w-full rounded-xl border border-white/[0.08] bg-[#090d12] px-3 py-3 text-sm text-white outline-none focus:border-[#B7DD7A]" />
          </label>
          <div className="hidden h-px bg-white/[0.09] md:mb-5 md:block" />
          <label className="text-xs font-bold text-slate-400">Closes
            <input required type="datetime-local" value={closesAt} onChange={(event) => setClosesAt(event.target.value)} className="mt-2 w-full rounded-xl border border-white/[0.08] bg-[#090d12] px-3 py-3 text-sm text-white outline-none focus:border-[#B7DD7A]" />
          </label>
        </div>
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-white/[0.06] pt-4">
          <p className="text-[10px] text-slate-500">The player pool becomes available only inside this period.</p>
          <button type="submit" className="rounded-lg bg-[#B7DD7A] px-4 py-2.5 text-xs font-black text-[#172019]">Schedule window</button>
        </div>
      </form>
      {notice && <MessageNotice message={notice} tone="success" />}
      {error && <MessageNotice message={error} tone="error" />}
      <section className="rounded-2xl border border-white/[0.07] bg-[#0d1318] p-5">
        <h2 className="font-display text-lg font-black">Scouting windows</h2>
        <div className="mt-3 grid gap-3">
          {(data?.windows ?? []).map((window) => {
            const opens = formatScoutingDate(window.starts_at)
            const closes = formatScoutingDate(window.ends_at)
            const now = Date.now()
            const status = now >= new Date(window.ends_at).getTime()
              ? 'Closed'
              : now >= new Date(window.starts_at).getTime()
                ? 'Live'
                : 'Scheduled'
            const statusClass = status === 'Live'
              ? 'border-[#B7DD7A]/25 bg-[#B7DD7A]/10 text-[#B7DD7A]'
              : status === 'Closed'
                ? 'border-slate-500/20 bg-slate-500/10 text-slate-400'
                : 'border-sky-400/20 bg-sky-400/10 text-sky-300'
            return (
              <article key={window.id} className="grid gap-3 rounded-xl border border-white/[0.07] bg-[#090d12] p-3 sm:grid-cols-[64px_1fr_64px_auto] sm:items-center">
                <div className="rounded-lg border border-white/[0.08] bg-white/[0.03] px-2 py-2 text-center">
                  <p className="text-[9px] font-bold uppercase text-[#B7DD7A]">{opens.weekday}</p>
                  <p className="mt-0.5 font-mono text-lg font-black text-white">{opens.date.split(' ')[0]}</p>
                </div>
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-xs font-bold text-white">Window {window.id}</p>
                    <span className={`rounded-md border px-2 py-0.5 text-[9px] font-bold uppercase tracking-wider ${statusClass}`}>{status}</span>
                  </div>
                  <p className="mt-1 text-[10px] text-slate-500">{opens.date} · {opens.time} <span className="text-slate-600">→</span> {closes.date} · {closes.time}</p>
                </div>
                <div className="hidden rounded-lg border border-white/[0.06] px-2 py-2 text-center sm:block">
                  <p className="text-[9px] font-bold uppercase text-slate-600">Length</p>
                  <p className="mt-1 text-[10px] font-bold text-slate-300">{formatScoutingDuration(window.starts_at, window.ends_at)}</p>
                </div>
                <button type="button" onClick={() => void closeWindow(window.id)} className="justify-self-start rounded-md border border-red-400/20 px-2.5 py-1.5 text-[10px] font-bold text-red-300 hover:bg-red-400/10 sm:justify-self-end">Close window</button>
              </article>
            )
          })}
          {!data?.windows.length && <p className="py-4 text-xs text-slate-500">No scouting windows scheduled.</p>}
        </div>
      </section>
      <section className="overflow-hidden rounded-2xl border border-white/[0.07] bg-[#0d1318]">
        <div className="border-b border-white/[0.07] px-5 py-4">
          <h2 className="font-display text-lg font-black">Watchlist activity</h2>
          <p className="mt-1 text-xs text-slate-500">Latest player discoveries with organisation ownership.</p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px] text-left">
            <thead><tr className="border-b border-white/[0.06] text-[9px] uppercase tracking-wider text-slate-600"><th className="px-4 py-3">Organisation</th><th className="px-4 py-3">Scout account</th><th className="px-4 py-3">Player</th><th className="px-4 py-3">Ability</th><th className="px-4 py-3">Added</th></tr></thead>
            <tbody>{(data?.activity ?? []).map((item) => (
              <tr key={item.id} className="border-b border-white/[0.04] text-xs text-slate-300 last:border-0">
                <td className="px-4 py-3 font-semibold">{item.organisation_name}</td>
                <td className="px-4 py-3 text-slate-400">{item.user_email}</td>
                <td className="px-4 py-3 font-bold text-white">{item.player_name} <span className="font-mono text-[10px] text-slate-600">EQ-{String(item.player_id).padStart(4, '0')}</span></td>
                <td className="px-4 py-3 font-mono text-[#B7DD7A]">{item.player_ability}</td>
                <td className="px-4 py-3 text-slate-500">{new Date(item.added_at).toLocaleString()}</td>
              </tr>
            ))}</tbody>
          </table>
          {!data?.activity.length && <p className="p-5 text-center text-xs text-slate-500">No scouting activity recorded yet.</p>}
        </div>
      </section>
    </section>
  )
}

export function AdminSeasonsLive() {
  const [data, setData] = useState<{
    organisations: AdminOrganisation[]
    leagues: AdminLeague[]
    fixtures: AdminFixture[]
  } | null>(null)
  const [selectedLeagueId, setSelectedLeagueId] = useState('')
  const [standings, setStandings] = useState<LeagueStanding[]>([])
  const [opensAt, setOpensAt] = useState('')
  const [closesAt, setClosesAt] = useState('')
  const [transfer, setTransfer] = useState<TransferWindowData | null>(null)
  const [leagueName, setLeagueName] = useState('')
  const [city, setCity] = useState('')
  const [country, setCountry] = useState('')
  const [season, setSeason] = useState('Season 1')
  const [seasonStartsAt, setSeasonStartsAt] = useState('')
  const [selectedOrganisationIds, setSelectedOrganisationIds] = useState<number[]>([])
  const [homeOrganisationId, setHomeOrganisationId] = useState('')
  const [opponentOrganisationId, setOpponentOrganisationId] = useState('')
  const [kickoff, setKickoff] = useState('')
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [resultModal, setResultModal] = useState<{ fixtureId: number; home: string; away: string; opponent: string } | null>(null)
  const [deleteFixtureModal, setDeleteFixtureModal] = useState<AdminFixture | null>(null)

  async function refresh() {
    try {
      const [seasons, transferState] = await Promise.all([
        api.get<typeof data>('/admin/seasons'),
        api.get<TransferWindowData>('/admin/transfers/window'),
      ])
      setData(seasons)
      setTransfer(transferState)
      if (!selectedLeagueId && seasons?.leagues?.[0]) {
        setSelectedLeagueId(String(seasons.leagues[0].id))
      }
      setError('')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to load league and transfer data')
    }
  }

  useEffect(() => { void refresh() }, [])

  useEffect(() => {
    let active = true
    if (!selectedLeagueId) {
      setStandings([])
      return () => { active = false }
    }
    api.get<{ standings: LeagueStanding[] }>(`/admin/leagues/${selectedLeagueId}/standings`)
      .then((response) => active && setStandings(response.standings))
      .catch((reason: unknown) => active && setError(reason instanceof Error ? reason.message : 'Unable to load league table'))
    return () => { active = false }
  }, [selectedLeagueId, data?.fixtures])

  const selectedLeague = data?.leagues.find((league) => String(league.id) === selectedLeagueId)
  const leagueOrganisations = (data?.organisations ?? []).filter((organisation) =>
    selectedLeague?.organisation_ids
      ? selectedLeague.organisation_ids.includes(organisation.id)
      : selectedLeague
        && organisation.city?.toLocaleLowerCase() === selectedLeague.city.toLocaleLowerCase()
        && organisation.country?.toLocaleLowerCase() === selectedLeague.country.toLocaleLowerCase(),
  )
  const eligibleLeagueOrganisations = (data?.organisations ?? []).filter((organisation) =>
    organisation.city?.trim().toLocaleLowerCase() === city.trim().toLocaleLowerCase()
    && organisation.country?.trim().toLocaleLowerCase() === country.trim().toLocaleLowerCase(),
  )
  const selectedWindow = transfer?.window

  async function createLeague(event: FormEvent) {
    event.preventDefault()
    setError('')
    setNotice('')
    try {
      const league = await api.post<AdminLeague>('/admin/leagues', {
        name: leagueName.trim(),
        city: city.trim(),
        country: country.trim(),
        season: season.trim(),
        organisation_ids: selectedOrganisationIds,
        ...(seasonStartsAt ? { season_starts_at: new Date(seasonStartsAt).toISOString() } : {}),
      })
      setLeagueName('')
      setCity('')
      setCountry('')
      setSelectedOrganisationIds([])
      setSelectedLeagueId(String(league.id))
      setSeasonStartsAt('')
      setNotice(`League created · ${league.clubs_enrolled ?? 0} clubs enrolled · ${league.fixtures_generated ?? 0} fixtures generated · 6 matches per club (3 home, 3 away) across 7 days.`)
      await refresh()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to create league')
    }
  }

  async function scheduleFixture(event: FormEvent) {
    event.preventDefault()
    setError('')
    setNotice('')
    if (!selectedLeagueId || homeOrganisationId === opponentOrganisationId) {
      setError('Choose a league and two different clubs.')
      return
    }
    try {
      await api.post('/admin/matches', {
        league_id: Number(selectedLeagueId),
        organisation_id: Number(homeOrganisationId),
        opponent_organisation_id: Number(opponentOrganisationId),
        kickoff_at: new Date(kickoff).toISOString(),
      })
      setNotice('Fixture scheduled.')
      setHomeOrganisationId('')
      setOpponentOrganisationId('')
      setKickoff('')
      await refresh()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to schedule fixture')
    }
  }

  async function recordResult() {
    if (!resultModal) return
    setBusy(true)
    setError('')
    try {
      await api.post(`/admin/matches/${resultModal.fixtureId}/result`, {
        home_score: Number(resultModal.home),
        away_score: Number(resultModal.away),
      })
      setNotice('Match result saved and league table recalculated.')
      setResultModal(null)
      await refresh()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to save result')
    } finally {
      setBusy(false)
    }
  }

  async function removeScheduledFixture() {
    if (!deleteFixtureModal) return
    setBusy(true)
    setError('')
    try {
      await api.delete(`/admin/matches/${deleteFixtureModal.id}`)
      setDeleteFixtureModal(null)
      setNotice('Scheduled fixture removed. Its open league slots can now be manually rescheduled.')
      await refresh()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to remove scheduled fixture')
    } finally {
      setBusy(false)
    }
  }

  async function openTransferWindow(event: FormEvent) {
    event.preventDefault()
    setError('')
    setNotice('')
    const opens = new Date(opensAt)
    const closes = new Date(closesAt)
    if (!opensAt || !closesAt || closes <= opens) {
      setError('Choose a transfer-window closing time later than its opening time.')
      return
    }
    try {
      await api.post('/admin/transfers/window', {
        opens_at: opens.toISOString(),
        closes_at: closes.toISOString(),
      })
      setOpensAt('')
      setClosesAt('')
      setNotice('Transfer window scheduled.')
      await refresh()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to open transfer window')
    }
  }

  async function closeTransferWindow() {
    if (!selectedWindow) return
    setError('')
    try {
      await api.post(`/admin/transfers/window/${selectedWindow.id}/close`, {})
      setNotice('Transfer window closed.')
      await refresh()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to close transfer window')
    }
  }

  const fixtures = (data?.fixtures ?? []).filter((fixture) => !selectedLeagueId || fixture.league_id === Number(selectedLeagueId))

  return (
    <section className="space-y-5">
      <Header title="League & Season Management" detail="Create city leagues, schedule fixtures, record results and publish a match-based table." icon={<Landmark size={18} />} />
      <div className="grid gap-4 xl:grid-cols-2">
        <form onSubmit={createLeague} className="rounded-2xl border border-white/[0.07] bg-[#0d1318] p-5">
          <h2 className="font-display text-lg font-black">Create league</h2>
          <p className="mt-1 text-xs text-slate-500">Choose exactly 25 clubs from the selected location. Each club plays 6 fixtures (3 home, 3 away) across a 7-day season.</p>
          <div className="mt-4 grid gap-3">
            <input required maxLength={100} value={leagueName} onChange={(event) => setLeagueName(event.target.value)} placeholder="League name" className="rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white" />
            <div className="grid grid-cols-2 gap-3">
              <input required value={city} onChange={(event) => { setCity(event.target.value); setSelectedOrganisationIds([]) }} placeholder="City" className="rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white" />
              <input required value={country} onChange={(event) => { setCountry(event.target.value); setSelectedOrganisationIds([]) }} placeholder="Country" className="rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white" />
            </div>
            <input required maxLength={30} value={season} onChange={(event) => setSeason(event.target.value)} placeholder="Season name" className="rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white" />
            <label className="text-xs font-bold text-slate-400">Season begins (optional)
              <input type="datetime-local" value={seasonStartsAt} onChange={(event) => setSeasonStartsAt(event.target.value)} className="mt-2 w-full rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white" />
            </label>
            <div className="rounded-xl border border-white/[0.07] bg-[#090d12] p-3">
              <div className="flex items-center justify-between gap-3">
                <p className="text-xs font-bold text-slate-300">League clubs <span className="font-mono text-[#B7DD7A]">{selectedOrganisationIds.length}/25</span></p>
                <div className="flex gap-2">
                  <button type="button" onClick={() => setSelectedOrganisationIds(eligibleLeagueOrganisations.slice(0, 25).map((club) => club.id))} className="text-[10px] font-bold text-[#B7DD7A]">Select first 25</button>
                  <button type="button" onClick={() => setSelectedOrganisationIds([])} className="text-[10px] font-bold text-slate-400">Clear</button>
                </div>
              </div>
              <div className="mt-2 max-h-36 space-y-1 overflow-y-auto">
                {eligibleLeagueOrganisations.map((club) => {
                  const checked = selectedOrganisationIds.includes(club.id)
                  return (
                    <label key={club.id} className="flex items-center gap-2 rounded-md px-2 py-1.5 text-xs text-slate-300 hover:bg-white/[0.04]">
                      <input
                        type="checkbox"
                        checked={checked}
                        disabled={!checked && selectedOrganisationIds.length >= 25}
                        onChange={(event) => setSelectedOrganisationIds((current) =>
                          event.target.checked
                            ? [...current, club.id]
                            : current.filter((id) => id !== club.id),
                        )}
                        className="accent-[#B7DD7A]"
                      />
                      {club.name}
                    </label>
                  )
                })}
                {eligibleLeagueOrganisations.length === 0 && <p className="px-2 py-3 text-xs text-slate-500">No clubs match this city and country yet.</p>}
              </div>
              {eligibleLeagueOrganisations.length < 25 && <p className="mt-2 text-[10px] text-amber-300">This location has {eligibleLeagueOrganisations.length} eligible clubs; 25 are required.</p>}
            </div>
            <button type="submit" disabled={selectedOrganisationIds.length !== 25} className="rounded-lg bg-[#B7DD7A] px-4 py-2.5 text-xs font-black text-[#172019] disabled:cursor-not-allowed disabled:opacity-40">Create league</button>
          </div>
        </form>

        <form onSubmit={scheduleFixture} className="rounded-2xl border border-white/[0.07] bg-[#0d1318] p-5">
          <h2 className="font-display text-lg font-black">Schedule fixture manually</h2>
          <p className="mt-1 text-xs text-slate-500">Use an open season slot. Remove a scheduled fixture first to replace it; each club must finish with 3 home and 3 away matches.</p>
          <div className="mt-4 grid gap-3">
            <select required value={selectedLeagueId} onChange={(event) => setSelectedLeagueId(event.target.value)} className="rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white">
              <option value="">Select league</option>
              {(data?.leagues ?? []).map((league) => <option key={league.id} value={league.id}>{league.name} · {league.season}</option>)}
            </select>
            <div className="grid gap-3 sm:grid-cols-2">
              <select required value={homeOrganisationId} onChange={(event) => setHomeOrganisationId(event.target.value)} className="rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white">
                <option value="">Home club</option>
                {leagueOrganisations.map((organisation) => <option key={organisation.id} value={organisation.id}>{organisation.name}</option>)}
              </select>
              <select required value={opponentOrganisationId} onChange={(event) => setOpponentOrganisationId(event.target.value)} className="rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white">
                <option value="">Opponent</option>
                {leagueOrganisations.map((organisation) => <option key={organisation.id} value={organisation.id}>{organisation.name}</option>)}
              </select>
            </div>
            <input required type="datetime-local" value={kickoff} onChange={(event) => setKickoff(event.target.value)} className="rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white" />
            <button type="submit" disabled={!selectedLeagueId || leagueOrganisations.length < 2} className="rounded-lg bg-[#B7DD7A] px-4 py-2.5 text-xs font-black text-[#172019] disabled:opacity-40">Schedule fixture</button>
          </div>
        </form>
      </div>

      <section className="rounded-2xl border border-white/[0.07] bg-[#0d1318] p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div><h2 className="font-display text-lg font-black">Official standings</h2><p className="mt-1 text-xs text-slate-500">25 enrolled clubs · updated from completed match results.</p></div>
          <select value={selectedLeagueId} onChange={(event) => setSelectedLeagueId(event.target.value)} className="min-w-52 rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-xs text-white">
            <option value="">Select league</option>
            {(data?.leagues ?? []).map((league) => <option key={league.id} value={league.id}>{league.name} · {league.season}</option>)}
          </select>
        </div>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[720px] text-left">
            <thead><tr className="border-b border-white/[0.07] text-[9px] uppercase tracking-wider text-slate-600"><th className="px-3 py-3">Pos</th><th className="px-3 py-3">Club</th><th className="px-3 py-3">P</th><th className="px-3 py-3">W</th><th className="px-3 py-3">D</th><th className="px-3 py-3">L</th><th className="px-3 py-3">GF</th><th className="px-3 py-3">GA</th><th className="px-3 py-3">GD</th><th className="px-3 py-3">Pts</th><th className="px-3 py-3">Form</th></tr></thead>
            <tbody>{standings.map((row) => (
              <tr key={row.club_id} className="border-b border-white/[0.04] text-xs text-slate-300 last:border-0">
                <td className="px-3 py-3 font-mono text-slate-500">{row.position}</td>
                <td className="px-3 py-3 font-bold text-white">{row.club}</td>
                <td className="px-3 py-3">{row.played}</td><td className="px-3 py-3">{row.won}</td><td className="px-3 py-3">{row.drawn}</td><td className="px-3 py-3">{row.lost}</td>
                <td className="px-3 py-3">{row.goals_for}</td><td className="px-3 py-3">{row.goals_against}</td>
                <td className={`px-3 py-3 font-mono ${row.goal_difference > 0 ? 'text-[#B7DD7A]' : row.goal_difference < 0 ? 'text-red-300' : ''}`}>{row.goal_difference > 0 ? `+${row.goal_difference}` : row.goal_difference}</td>
                <td className="px-3 py-3 font-mono font-black text-white">{row.points}</td>
                <td className="px-3 py-3 font-mono text-[10px] tracking-wider text-[#B7DD7A]">{row.form.join(' ') || '—'}</td>
              </tr>
            ))}</tbody>
          </table>
          {!selectedLeagueId && <p className="p-5 text-center text-xs text-slate-500">Create or select a league to view its table.</p>}
          {selectedLeagueId && standings.length === 0 && <p className="p-5 text-center text-xs text-slate-500">Standings will appear after the league has been created.</p>}
        </div>
      </section>

      <section className="rounded-2xl border border-white/[0.07] bg-[#0d1318] p-5">
        <h2 className="font-display text-lg font-black">Fixtures & results</h2>
        <div className="mt-3 divide-y divide-white/[0.05]">
          {fixtures.map((fixture) => (
            <div key={fixture.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
              <div>
                <p className="text-xs font-bold text-white">{fixture.home_club ?? data?.organisations.find((club) => club.id === fixture.organisation_id)?.name ?? `Club ${fixture.organisation_id}`} <span className="text-slate-500">vs</span> {fixture.away_club ?? fixture.opponent_name}</p>
                <p className="mt-1 text-[10px] text-slate-500">{new Date(fixture.kickoff_at).toLocaleString()} · {fixture.status}</p>
              </div>
              {fixture.status === 'completed'
                ? <span className="font-mono text-sm font-black text-white">{fixture.home_score} — {fixture.away_score}</span>
                : <div className="flex gap-2"><button type="button" onClick={() => setResultModal({ fixtureId: fixture.id, home: '0', away: '0', opponent: fixture.away_club ?? fixture.opponent_name })} className="rounded-md border border-[#B7DD7A]/20 px-2.5 py-1.5 text-[10px] font-bold text-[#B7DD7A]">Record result</button><button type="button" onClick={() => setDeleteFixtureModal(fixture)} className="rounded-md border border-red-400/20 px-2.5 py-1.5 text-[10px] font-bold text-red-300">Remove</button></div>}
            </div>
          ))}
          {!fixtures.length && <p className="py-4 text-xs text-slate-500">No fixtures for this league.</p>}
        </div>
      </section>

      <section className="grid gap-5 xl:grid-cols-[1fr_auto] xl:items-center rounded-2xl border border-white/[0.07] bg-[#0d1318] p-5">
        <div>
          <h2 className="font-display text-lg font-black">Transfer window</h2>
          <p className="mt-1 text-xs text-slate-500">Opening and closing dates control when clubs can submit transfer or loan requests.</p>
          {selectedWindow && <p className="mt-3 text-xs text-slate-300">{selectedWindow.status.toUpperCase()} · {new Date(selectedWindow.opens_at).toLocaleString()} — {new Date(selectedWindow.closes_at).toLocaleString()}</p>}
        </div>
        {selectedWindow && selectedWindow.status !== 'closed' ? (
          <button type="button" onClick={() => void closeTransferWindow()} className="rounded-lg border border-red-400/20 px-4 py-2.5 text-xs font-bold text-red-300">Close transfer window</button>
        ) : (
          <form onSubmit={openTransferWindow} className="grid gap-2 sm:grid-cols-[1fr_1fr_auto]">
            <input required type="datetime-local" value={opensAt} onChange={(event) => setOpensAt(event.target.value)} aria-label="Transfer window opens" className="rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-xs text-white" />
            <input required type="datetime-local" value={closesAt} onChange={(event) => setClosesAt(event.target.value)} aria-label="Transfer window closes" className="rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-xs text-white" />
            <button type="submit" className="rounded-lg bg-[#B7DD7A] px-4 py-2.5 text-xs font-black text-[#172019]">Open window</button>
          </form>
        )}
      </section>
      {notice && <MessageNotice message={notice} tone="success" />}
      {error && <MessageNotice message={error} tone="error" />}

      {resultModal && (
        <div className="fixed inset-0 z-[80] flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setResultModal(null) }}>
          <section role="dialog" aria-modal="true" aria-labelledby="admin-result-title" className="w-full max-w-sm rounded-2xl border border-white/[0.08] bg-[#0d1318] p-5 shadow-2xl">
            <div className="flex items-start justify-between"><div><p className="text-[9px] font-bold uppercase tracking-widest text-[#B7DD7A]">Official fixture</p><h2 id="admin-result-title" className="mt-1 font-display text-lg font-black">Record result</h2><p className="mt-1 text-xs text-slate-500">Home club vs {resultModal.opponent}</p></div><button type="button" onClick={() => setResultModal(null)} aria-label="Close dialog" className="rounded-md p-1 text-slate-500 hover:text-white"><X size={16} /></button></div>
            <div className="mt-4 grid grid-cols-2 gap-3">
              <label className="text-xs text-slate-400">Home goals<input min="0" max="99" type="number" value={resultModal.home} onChange={(event) => setResultModal({ ...resultModal, home: event.target.value })} className="mt-2 w-full rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2 text-white" /></label>
              <label className="text-xs text-slate-400">Away goals<input min="0" max="99" type="number" value={resultModal.away} onChange={(event) => setResultModal({ ...resultModal, away: event.target.value })} className="mt-2 w-full rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2 text-white" /></label>
            </div>
            <div className="mt-5 flex justify-end gap-2"><button type="button" onClick={() => setResultModal(null)} className="rounded-lg border border-white/10 px-3 py-2 text-xs text-slate-300">Cancel</button><button type="button" disabled={busy} onClick={() => void recordResult()} className="rounded-lg bg-[#B7DD7A] px-3 py-2 text-xs font-black text-[#172019] disabled:opacity-50">{busy ? 'Saving…' : 'Save result'}</button></div>
          </section>
        </div>
      )}
      {deleteFixtureModal && (
        <div className="fixed inset-0 z-[80] flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget && !busy) setDeleteFixtureModal(null) }}>
          <section role="dialog" aria-modal="true" aria-labelledby="delete-fixture-title" className="w-full max-w-sm rounded-2xl border border-white/[0.08] bg-[#0d1318] p-5 shadow-2xl">
            <p className="text-[9px] font-bold uppercase tracking-widest text-red-300">Schedule adjustment</p>
            <h2 id="delete-fixture-title" className="mt-1 font-display text-lg font-black">Remove scheduled fixture?</h2>
            <p className="mt-2 text-xs text-slate-400">{data?.organisations.find((club) => club.id === deleteFixtureModal.organisation_id)?.name ?? 'Home club'} vs {deleteFixtureModal.opponent_name}. Both clubs’ open slots can then be manually rescheduled.</p>
            {error && <MessageNotice message={error} tone="error" />}
            <div className="mt-5 flex justify-end gap-2"><button type="button" disabled={busy} onClick={() => setDeleteFixtureModal(null)} className="rounded-lg border border-white/10 px-3 py-2 text-xs text-slate-300">Keep fixture</button><button type="button" disabled={busy} onClick={() => void removeScheduledFixture()} className="rounded-lg bg-red-400 px-3 py-2 text-xs font-black text-[#241112] disabled:opacity-50">{busy ? 'Removing…' : 'Remove fixture'}</button></div>
          </section>
        </div>
      )}
    </section>
  )
}

const engineNames = [
  'ability', 'attributes', 'career', 'development', 'fatigue', 'fitness', 'form',
  'injuries', 'match_engine_integration', 'match_rating', 'morale', 'performance',
  'performance_calculator', 'personality_effects', 'player_lifecycle',
  'player_validation', 'potential', 'positions', 'progression', 'recovery',
  'retirement', 'training', 'valuation',
]

interface EngineRun {
  engine: string
  output: unknown
  created_at: string
}

interface EngineBatchProgress {
  job_id: string
  status: 'queued' | 'running' | 'completed' | 'failed'
  total_players: number
  processed_players: number
  succeeded_players: number
  skipped_players: number
  skipped_details: { player_id: number; reason: string }[]
  current_player_id: number | null
  error: string | null
}

export function AdminEngineLive() {
  const [searchParams] = useSearchParams()
  const presetPlayerId = searchParams.get('playerId')
  const [playerId, setPlayerId] = useState(presetPlayerId ?? '')
  const [report, setReport] = useState<{ engines: Record<string, unknown> } | null>(null)
  const [runs, setRuns] = useState<EngineRun[]>([])
  const [output, setOutput] = useState<Record<string, unknown> | null>(null)
  const [error, setError] = useState('')
  const [running, setRunning] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [allPlayersModal, setAllPlayersModal] = useState(false)
  const [batchRunning, setBatchRunning] = useState(false)
  const [batchJob, setBatchJob] = useState<EngineBatchProgress | null>(null)

  useEffect(() => {
    if (!batchJob || !['queued', 'running'].includes(batchJob.status)) return

    let active = true
    let polling = false
    const pollStatus = async () => {
      if (polling) return
      polling = true
      try {
        const status = await api.get<EngineBatchProgress>(
          `/admin/engine/run-all/${encodeURIComponent(batchJob.job_id)}`,
        )
        if (active) {
          setBatchJob(status)
          setError('')
        }
      } catch (reason) {
        if (active) setError(reason instanceof Error ? reason.message : 'Unable to check engine batch progress')
      } finally {
        polling = false
      }
    }

    void pollStatus()
    const timer = window.setInterval(() => void pollStatus(), 1000)
    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [batchJob?.job_id, batchJob?.status])

  async function loadPlayer() {
    const id = Number(playerId)
    if (!Number.isInteger(id) || id < 1) {
      setError('Enter a valid Player ID.')
      return
    }
    setLoading(true)
    setError('')
    try {
      const saved = await api.get<{ report: { engines: Record<string, unknown> } | null; runs: EngineRun[] }>(`/admin/engine/${id}`)
      setReport(saved.report)
      setRuns(saved.runs)
      setOutput(null)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to load player engine data')
    } finally {
      setLoading(false)
    }
  }

  async function runEngine(engine: string) {
    const id = Number(playerId)
    if (!Number.isInteger(id) || id < 1) {
      setError('Enter a valid Player ID.')
      return
    }
    setRunning(engine)
    setError('')
    try {
      const result = await api.post<{ output: unknown; report: { engines: Record<string, unknown> }; run: EngineRun }>(`/admin/engine/${id}/${engine}`, {})
      setOutput({ engine, output: result.output })
      setReport(result.report)
      setRuns((current) => [result.run, ...current].slice(0, 50))
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to run engine')
    } finally {
      setRunning(null)
    }
  }

  async function runForAllPlayers() {
    setBatchRunning(true)
    setError('')
    setBatchJob(null)
    try {
      const result = await api.post<EngineBatchProgress>('/admin/engine/run-all', {})
      setBatchJob(result)
      setAllPlayersModal(false)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to run engines for all players')
    } finally {
      setBatchRunning(false)
    }
  }

  const batchIsActive = batchJob !== null && ['queued', 'running'].includes(batchJob.status)
  const batchProgress = batchJob && batchJob.total_players > 0
    ? Math.round((batchJob.processed_players / batchJob.total_players) * 100)
    : batchJob?.status === 'completed' ? 100 : 0

  return (
    <section className="space-y-5">
      <Header title="Game Engine" detail="Run saved player analysis projections without changing live player state." icon={<Cpu size={18} />} />
      <div className="rounded-2xl border border-white/[0.07] bg-[#0d1318] p-5">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#B7DD7A]/15 bg-[#B7DD7A]/[0.04] p-4">
          <div><p className="text-xs font-black text-white">Database-wide player analysis</p><p className="mt-1 text-[10px] text-slate-500">Run every engine for every eligible player and save each report to that player.</p></div>
          <button type="button" disabled={batchRunning || batchIsActive || running !== null} onClick={() => setAllPlayersModal(true)} className="inline-flex items-center gap-2 rounded-lg bg-[#B7DD7A] px-3 py-2.5 text-[10px] font-black uppercase tracking-wider text-[#172019] disabled:opacity-50"><Play size={13} />{batchRunning ? 'Starting…' : batchIsActive ? 'Batch in progress…' : 'Run for all players'}</button>
        </div>
        <div className="flex flex-wrap items-end gap-3">
          <label className="block min-w-56 flex-1 text-xs font-bold text-slate-400">Player ID
            <input required type="number" min="1" value={playerId} onChange={(event) => setPlayerId(event.target.value)} placeholder="Example: 1" className="mt-2 w-full rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white outline-none focus:border-[#B7DD7A]" />
          </label>
          <button type="button" disabled={loading} onClick={() => void loadPlayer()} className="inline-flex items-center gap-2 rounded-lg border border-white/10 px-4 py-2.5 text-xs font-bold text-slate-200 disabled:opacity-50"><RefreshCw size={13} className={loading ? 'animate-spin' : ''} />Load saved runs</button>
        </div>
        {error && <MessageNotice message={error} tone="error" />}
        {batchJob && <section className="rounded-2xl border border-[#B7DD7A]/20 bg-[#0d1318] p-5" aria-live="polite">
          <div className="flex flex-wrap items-start justify-between gap-3"><div><p className="text-[9px] font-bold uppercase tracking-widest text-[#B7DD7A]">Database-wide engine run</p><h2 className="mt-1 text-sm font-black text-white">{batchJob.status === 'completed' ? 'Batch complete' : batchJob.status === 'failed' ? 'Batch stopped' : 'Processing player reports'}</h2><p className="mt-1 text-[10px] text-slate-500">{batchJob.current_player_id ? `Currently processing EQ-${String(batchJob.current_player_id).padStart(4, '0')}` : batchIsActive ? 'Preparing next player…' : `Job ${batchJob.job_id.slice(0, 8)}`}</p></div><span className={`rounded-full border px-2.5 py-1 text-[9px] font-bold uppercase ${batchJob.status === 'failed' ? 'border-red-300/20 text-red-300' : batchIsActive ? 'border-amber-300/20 text-amber-200' : 'border-[#B7DD7A]/20 text-[#B7DD7A]'}`}>{batchJob.status}</span></div>
          <div className="mt-4"><div className="mb-1.5 flex justify-between text-[10px] text-slate-400"><span>{batchJob.processed_players.toLocaleString()} of {batchJob.total_players.toLocaleString()} players</span><span className="font-mono">{batchProgress}%</span></div><div className="h-2 overflow-hidden rounded-full bg-white/[0.07]" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={batchProgress} aria-label="Player engine batch progress"><div className="h-full rounded-full bg-[#B7DD7A] transition-[width] duration-500" style={{ width: `${batchProgress}%` }} /></div></div>
          <div className="mt-4 grid gap-2 sm:grid-cols-3"><SmallMetric label="Processed" value={batchJob.processed_players} /><SmallMetric label="Reports saved" value={batchJob.succeeded_players} /><SmallMetric label="Skipped" value={batchJob.skipped_players} /></div>
          {batchJob.error && <MessageNotice message={`Batch error: ${batchJob.error}`} tone="error" />}
          {batchJob.skipped_details.length > 0 && <details className="mt-3 rounded-lg border border-white/[0.06] p-3"><summary className="cursor-pointer text-xs font-bold text-amber-200">Skipped player details (showing up to 100)</summary><ul className="mt-2 max-h-40 space-y-1 overflow-y-auto text-[10px] text-slate-400">{batchJob.skipped_details.map((item) => <li key={item.player_id}>EQ-{String(item.player_id).padStart(4, '0')}: {item.reason}</li>)}</ul></details>}
        </section>}
        <div className="mt-5 grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
          <button type="button" disabled={running !== null || batchIsActive} onClick={() => void runEngine('run_all')} className="rounded-lg bg-[#B7DD7A] px-3 py-2.5 text-left text-[10px] font-black uppercase tracking-wider text-[#172019] disabled:opacity-50">{running === 'run_all' ? 'Running…' : 'Run all engines'}</button>
          {engineNames.map((engine) => <button key={engine} type="button" disabled={running !== null || batchIsActive} onClick={() => void runEngine(engine)} className="rounded-lg border border-white/[0.08] bg-white/[0.03] px-3 py-2.5 text-left text-[10px] font-black uppercase tracking-wider text-slate-300 hover:border-[#B7DD7A]/30 disabled:opacity-50">{running === engine ? 'Running…' : engine.replaceAll('_', ' ')}</button>)}
        </div>
      </div>
      {output && <OutputPanel title="Latest engine output" value={output} />}
      {report && <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {Object.entries(report.engines ?? {}).map(([name, value]) => <article key={name} className="rounded-xl border border-white/[0.07] bg-[#0d1318] p-4"><p className="text-[9px] font-bold uppercase tracking-wider text-[#B7DD7A]">{name.replaceAll('_', ' ')}</p><pre className="mt-2 max-h-36 overflow-auto whitespace-pre-wrap break-words font-mono text-[10px] leading-4 text-slate-300">{JSON.stringify(value, null, 2)}</pre></article>)}
      </div>}
      <section className="overflow-hidden rounded-2xl border border-white/[0.07] bg-[#0d1318]">
        <div className="flex items-center gap-2 border-b border-white/[0.07] px-5 py-4"><Activity size={15} className="text-[#B7DD7A]" /><div><h2 className="font-display text-lg font-black">Saved player runs</h2><p className="mt-1 text-xs text-slate-500">Run outputs are stored with their player, engine and timestamp.</p></div></div>
        <div className="divide-y divide-white/[0.05]">
          {runs.map((run, index) => <details key={`${run.engine}-${run.created_at}-${index}`} className="group px-5 py-3"><summary className="flex cursor-pointer list-none items-center justify-between gap-3"><span className="text-xs font-bold capitalize text-slate-200">{run.engine.replaceAll('_', ' ')}</span><span className="text-[10px] text-slate-600">{new Date(run.created_at).toLocaleString()}</span></summary><pre className="mt-3 overflow-auto whitespace-pre-wrap break-words rounded-lg border border-white/[0.05] bg-[#090d12] p-3 font-mono text-[10px] leading-4 text-slate-300">{JSON.stringify(run.output, null, 2)}</pre></details>)}
          {!runs.length && <p className="p-5 text-center text-xs text-slate-500">Load a player to view saved engine runs.</p>}
        </div>
      </section>
      {allPlayersModal && <div className="fixed inset-0 z-[80] flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget && !batchRunning) setAllPlayersModal(false) }}><section role="dialog" aria-modal="true" aria-labelledby="run-all-players-title" className="w-full max-w-md rounded-2xl border border-white/[0.08] bg-[#0d1318] p-5 shadow-2xl"><p className="text-[9px] font-bold uppercase tracking-widest text-[#B7DD7A]">Bulk engine run</p><h2 id="run-all-players-title" className="mt-1 font-display text-xl font-black">Run engines for every player?</h2><p className="mt-3 text-xs leading-5 text-slate-400">This recalculates and saves the analysis report for all eligible players in the database. It does not apply training, injuries or projections to live player records. Players missing core generated data will be listed as skipped.</p><div className="mt-5 flex justify-end gap-2"><button type="button" disabled={batchRunning} onClick={() => setAllPlayersModal(false)} className="rounded-lg border border-white/10 px-3 py-2 text-xs text-slate-300">Cancel</button><button type="button" disabled={batchRunning} onClick={() => void runForAllPlayers()} className="rounded-lg bg-[#B7DD7A] px-3 py-2 text-xs font-black text-[#172019] disabled:opacity-50">{batchRunning ? 'Running…' : 'Run all player engines'}</button></div></section></div>}
    </section>
  )
}

export function AdminImagesLive() {
  const [data, setData] = useState<{
    running: boolean
    generated: number
    pending: number
    succeeded: number
    failed: number
    attempted: number
    queued: number
    job_type: string | null
    current_player_id: number | null
    errors: { player_id: number; message: string }[]
  } | null>(null)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const completed = (data?.succeeded ?? 0) + (data?.failed ?? 0)
  const progress = data?.queued ? Math.min(100, Math.round((completed / data.queued) * 100)) : 0

  async function refresh() {
    try {
      setData(await api.get<NonNullable<typeof data>>('/admin/portraits/status'))
      setError('')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to load portrait status')
    }
  }

  useEffect(() => { void refresh(); const timer = window.setInterval(() => void refresh(), 10000); return () => window.clearInterval(timer) }, [])

  async function generate() {
    setNotice('')
    setError('')
    try {
      await api.post('/admin/portraits/generate-missing', {})
      setNotice('Portrait generation started.')
      await refresh()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to start portrait generation')
    }
  }

  return (
    <section className="space-y-5">
      <Header title="Image Generation" detail="Monitor portrait coverage and start a missing-image batch." icon={<Image size={18} />} />
      <div className="grid gap-3 sm:grid-cols-4">
        <SmallMetric label="Generated" value={data?.generated ?? 0} />
        <SmallMetric label="Pending" value={data?.pending ?? 0} />
        <SmallMetric label="Succeeded" value={data?.succeeded ?? 0} />
        <SmallMetric label="Failed" value={data?.failed ?? 0} />
      </div>
      {data?.job_type === 'batch' && data.queued > 0 && <div className="space-y-2" aria-live="polite"><div className="flex justify-between gap-3 text-xs"><span className="text-slate-300">Batch progress</span><span className="tabular-nums text-slate-400">{completed}/{data.queued} · {progress}%</span></div><div role="progressbar" aria-label="Portrait generation progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={progress} className="h-2 overflow-hidden rounded-full bg-white/10"><div className="h-full rounded-full bg-[#B7DD7A] transition-[width] duration-500" style={{ width: `${progress}%` }} /></div><p className="text-xs text-slate-400">Attempted {data.attempted}{data.running && data.current_player_id ? ` · Processing player #${data.current_player_id}` : data.running ? ' · Waiting for next player' : ''}</p></div>}
      <button type="button" disabled={data?.running} onClick={() => void generate()} className="rounded-lg bg-[#B7DD7A] px-4 py-2.5 text-xs font-black text-[#172019] disabled:opacity-50">{data?.running ? 'Generation running…' : 'Generate missing portraits'}</button>
      {notice && <MessageNotice message={notice} tone="success" />}
      {error && <MessageNotice message={error} tone="error" />}
      {!!data?.errors.length && <section className="space-y-2 border-t border-white/10 pt-4" aria-live="polite"><h2 className="text-sm font-bold text-red-300">Recent generation failures</h2><ul className="space-y-2">{data.errors.slice(-5).reverse().map((item, index) => <li key={`${item.player_id}-${index}`} className="text-xs leading-5 text-slate-400"><span className="font-semibold text-slate-200">Player #{item.player_id}:</span> {item.message}</li>)}</ul></section>}
    </section>
  )
}

function OutputPanel({ title, value }: { title: string; value: Record<string, unknown> }) {
  return <section className="rounded-2xl border border-white/[0.07] bg-[#0d1318] p-5"><p className="text-[10px] font-bold uppercase tracking-wider text-[#B7DD7A]">{title}</p><pre className="mt-3 max-h-[360px] overflow-auto whitespace-pre-wrap break-words rounded-xl border border-white/[0.05] bg-[#090d12] p-4 font-mono text-[11px] leading-5 text-slate-300">{JSON.stringify(value, null, 2)}</pre></section>
}

function Header({ title, detail, icon }: { title: string; detail: string; icon: ReactNode }) {
  return <header className="flex items-center gap-3"><span className="grid h-10 w-10 place-items-center rounded-xl border border-[#B7DD7A]/20 bg-[#B7DD7A]/10 text-[#B7DD7A]">{icon}</span><div><p className="text-[10px] font-bold uppercase tracking-wider text-slate-600">Administration</p><h1 className="mt-1 font-display text-3xl font-black">{title}</h1><p className="mt-1 text-sm text-slate-500">{detail}</p></div></header>
}

function SmallMetric({ label, value }: { label: string; value: number }) {
  return <div className="rounded-xl border border-white/[0.07] bg-[#0d1318] p-4"><p className="text-[9px] font-bold uppercase text-slate-600">{label}</p><p className="mt-2 font-mono text-xl font-black">{value.toLocaleString()}</p></div>
}

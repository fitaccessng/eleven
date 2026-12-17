import { FormEvent, useCallback, useEffect, useState } from 'react'
import { MessageNotice } from '../../components/common/MessageModal'
import { CalendarClock, Clock3, Swords } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Panel } from '../../components/common/Panel'
import { StateMessage } from '../../components/common/StateMessage'
import { api } from '../../services/api'

interface MatchFixture {
  id: number
  organisation_id?: number
  opponent_organisation_id?: number | null
  opponent_name: string
  kickoff_at: string
  status: string
  home_club?: string
  away_club?: string
  is_home?: boolean
  home_score?: number | null
  away_score?: number | null
  events?: MatchEvent[]
  team_stats?: {
    home?: { possession?: number; shots?: number }
    away?: { possession?: number; shots?: number }
  } | null
  player_stats?: MatchPlayerStat[]
  readiness?: {
    state: string
    ready: boolean
    clubs: Record<string, { ready: boolean; starting_players: number; formation: string | null; tactic: string | null }>
  }
  lineups?: {
    home?: { club_name: string; formation: string | null; tactic: string | null; starting: { player_name: string; position: string | null; available: boolean }[] }
    away?: { club_name: string; formation: string | null; tactic: string | null; starting: { player_name: string; position: string | null; available: boolean }[] }
  }
  prediction?: {
    predicted_home_score: number
    predicted_away_score: number
    home_win_probability: number
    draw_probability: number
    away_win_probability: number
  } | null
  match_report?: {
    events?: MatchEvent[]
    player_stats?: MatchPlayerStat[]
  } | null
}

interface MatchEvent {
  minute: number
  type: string
  description?: string
  player_name?: string | null
  assist_player_name?: string | null
  team_name?: string
  club_id?: number
  player_id?: number | null
  assist_player_id?: number | null
}

interface MatchPlayerStat {
  player_id: number
  player_name: string
  team_name?: string
  organisation_id?: number
  position?: string | null
  rating?: number
  goals: number
  assists: number
}

interface MatchSession {
  organisation_name: string
  live_match: MatchFixture | null
  scheduling_allowed: boolean
  session_ends_at: string | null
  upcoming_matches: MatchFixture[]
  recent_results?: MatchFixture[]
}

function localDateTimeMinimum() {
  return new Date(Date.now() - new Date().getTimezoneOffset() * 60_000)
    .toISOString()
    .slice(0, 16)
}

export function MatchCentre() {
  const [session, setSession] = useState<MatchSession | null>(null)
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  const [opponentName, setOpponentName] = useState('')
  const [kickoffAt, setKickoffAt] = useState('')
  const [minimumKickoff] = useState(localDateTimeMinimum)
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)
  const [notice, setNotice] = useState('')
  const [matchDetails, setMatchDetails] = useState<Record<number, MatchFixture>>({})
  const [detailLoadingId, setDetailLoadingId] = useState<number | null>(null)
  const [detailError, setDetailError] = useState('')

  const refreshSession = useCallback(async () => {
    try {
      setSession(await api.get<MatchSession>('/matches/session'))
      setLoadError('')
    } catch (reason) {
      setLoadError(reason instanceof Error ? reason.message : 'Unable to load the competition session.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void refreshSession()
    const timer = window.setInterval(() => void refreshSession(), 15_000)
    return () => window.clearInterval(timer)
  }, [refreshSession])

  async function scheduleMatch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitting(true)
    setFormError(null)
    setNotice('')
    try {
      await api.post<MatchFixture>('/matches', {
        opponent_name: opponentName,
        kickoff_at: new Date(kickoffAt).toISOString(),
      })
      setOpponentName('')
      setKickoffAt('')
      setNotice('Fixture scheduled. It will appear in the competition list.')
      await refreshSession()
    } catch (reason) {
      setFormError(reason instanceof Error ? reason.message : 'Unable to schedule this match.')
      await refreshSession()
    } finally {
      setSubmitting(false)
    }
  }

  async function toggleMatchDetails(fixtureId: number) {
    setDetailError('')
    if (matchDetails[fixtureId]) {
      setMatchDetails((current) => {
        const next = { ...current }
        delete next[fixtureId]
        return next
      })
      return
    }

    setDetailLoadingId(fixtureId)
    try {
      const details = await api.get<MatchFixture>(`/matches/${fixtureId}`)
      setMatchDetails((current) => ({ ...current, [fixtureId]: details }))
      if (details.status === 'completed') await refreshSession()
    } catch (reason) {
      setDetailError(reason instanceof Error ? reason.message : 'Unable to load match details.')
    } finally {
      setDetailLoadingId(null)
    }
  }

  const upcoming = session?.upcoming_matches ?? []
  const recentResults = session?.recent_results ?? []
  const liveMatch = session?.live_match
  const liveTeams = liveMatch ? fixtureTeams(liveMatch) : null

  function fixtureLabel(match: MatchFixture) {
    if (match.home_club && match.away_club) return `${match.home_club} vs ${match.away_club}`
    return `vs ${match.opponent_name}`
  }

  function fixtureTeams(match: MatchFixture) {
    const opponent = match.opponent_name
    return {
      home: match.home_club ?? (match.is_home === false ? opponent : session?.organisation_name ?? 'Home club'),
      away: match.away_club ?? (match.is_home === false ? session?.organisation_name ?? 'Away club' : opponent),
    }
  }

  function MatchDetail({ match }: { match: MatchFixture }) {
    const report = match.match_report
    const players = report?.player_stats ?? match.player_stats ?? []
    const events = report?.events ?? match.events ?? []
    const detailTeams = fixtureTeams(match)
    const homeLineup = match.lineups?.home
    const awayLineup = match.lineups?.away
    return (
      <div className="mt-3 space-y-3 border-t border-white/[0.06] pt-3">
        {match.status === 'completed' && match.home_score !== null && match.away_score !== null && (
          <p className="font-mono text-lg font-black text-[#B7DD7A]">{detailTeams.home} {match.home_score} — {match.away_score} {detailTeams.away}</p>
        )}
        {match.readiness && (
          <div className="flex flex-wrap items-center justify-between gap-2 text-[10px]">
            <span className="text-[#91A098]">Preparation: <strong className={match.readiness.ready ? 'text-[#B7DD7A]' : 'text-amber-300'}>{match.readiness.state}</strong></span>
            <span className="text-[#91A098]">{Object.values(match.readiness.clubs).filter((club) => club.ready).length}/2 clubs ready</span>
          </div>
        )}
        {match.prediction && (
          <div className="rounded-lg border border-[#B7DD7A]/15 bg-[#B7DD7A]/[0.04] p-3">
            <p className="text-[9px] font-bold uppercase tracking-wider text-[#91A098]">Pre-match prediction</p>
            <div className="mt-1 flex flex-wrap items-baseline justify-between gap-2">
              <p className="font-mono text-lg font-black text-[#E4E8DE]">{match.prediction.predicted_home_score} — {match.prediction.predicted_away_score}</p>
              <p className="text-[10px] text-[#A7B2A9]">Home {(match.prediction.home_win_probability * 100).toFixed(0)}% · Draw {(match.prediction.draw_probability * 100).toFixed(0)}% · Away {(match.prediction.away_win_probability * 100).toFixed(0)}%</p>
            </div>
          </div>
        )}
        {(homeLineup || awayLineup) && (
          <div className="grid gap-2 sm:grid-cols-2">
            {[homeLineup, awayLineup].map((lineup, index) => lineup && (
              <div key={`${match.id}-lineup-${index}`} className="rounded-lg border border-white/[0.06] bg-[#0A1211] p-3">
                <p className="text-[10px] font-bold text-[#E4E8DE]">{lineup.club_name} · {lineup.formation ?? 'Formation pending'} · {lineup.tactic ?? 'balanced'}</p>
                <p className="mt-1 text-[10px] leading-5 text-[#91A098]">
                  {lineup.starting.map((player) => `${player.player_name} (${player.position ?? '—'}${player.available ? '' : ', unavailable'})`).join(' · ') || 'No starting lineup saved'}
                </p>
              </div>
            ))}
          </div>
        )}
        {match.team_stats && (
          <div className="grid grid-cols-2 gap-2 text-[10px] text-[#91A098]">
            {[
              { label: 'Home', stats: match.team_stats.home },
              { label: 'Away', stats: match.team_stats.away },
            ].map(({ label, stats }) => {
              return (
                <p key={`${match.id}-stats-${label}`} className="rounded-md bg-[#0A1211] px-3 py-2">
                  {label}: {stats?.possession ?? '—'}% possession · {stats?.shots ?? '—'} shots
                </p>
              )
            })}
          </div>
        )}
        {players.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[420px] text-left">
              <thead><tr className="border-b border-white/[0.06] text-[9px] uppercase tracking-wider text-[#748078]"><th className="py-2 pr-3">Player</th><th className="py-2 pr-3">Club</th><th className="py-2 pr-3">Pos</th><th className="py-2 pr-3">Rating</th><th className="py-2">G / A</th></tr></thead>
              <tbody>{players.map((player) => (
                <tr key={player.player_id} className="border-b border-white/[0.04] text-[10px] text-[#A7B2A9] last:border-0">
                  <td className="py-1.5 pr-3 font-semibold text-[#E4E8DE]">{player.player_name}</td>
                  <td className="py-1.5 pr-3">{player.team_name ?? (player.organisation_id === match.organisation_id ? detailTeams.home : detailTeams.away)}</td>
                  <td className="py-1.5 pr-3">{player.position ?? '—'}</td>
                  <td className="py-1.5 pr-3 font-mono text-[#B7DD7A]">{player.rating?.toFixed(1) ?? '—'}</td>
                  <td className="py-1.5 font-mono">{player.goals} / {player.assists}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        )}
        {events.length > 0 && (
          <ol className="space-y-1.5 border-t border-white/[0.06] pt-3">
            {events.map((event, index) => {
              const scorer = players.find((player) => player.player_id === event.player_id)?.player_name
              const assister = players.find((player) => player.player_id === event.assist_player_id)?.player_name
              const team = event.team_name ?? (event.club_id === match.organisation_id ? detailTeams.home : detailTeams.away)
              const description = event.description ?? `${event.type.replaceAll('_', ' ')}${scorer ? ` · ${scorer}` : ''}${assister ? ` (assist: ${assister})` : ''}`
              return (
                <li key={`${match.id}-${event.minute}-${index}`} className="flex gap-2 text-[10px] text-[#A7B2A9]">
                  <span className="w-8 shrink-0 font-mono text-[#91A098]">{event.minute}'</span>
                  <span>{description}{team ? ` · ${team}` : ''}</span>
                </li>
              )
            })}
          </ol>
        )}
      </div>
    )
  }

  return (
    <section className="mx-auto max-w-6xl space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4 rounded-2xl border border-[#34423C] bg-[radial-gradient(ellipse_at_85%_0%,rgba(183,221,122,.14),transparent_38%),linear-gradient(125deg,#17211f,#111918_62%,#12231b)] p-6 sm:p-8">
        <div>
          <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#B7DD7A]">Competition session</p>
          <h1 className="mt-2 font-display text-4xl font-bold text-[#F0EEE7]">Competition</h1>
          <p className="mt-2 max-w-xl text-sm leading-6 text-[#A7B2A9]">Follow official league fixtures, predictions and match reports. League matches are simulated automatically at kickoff.</p>
        </div>
        <Link to="/competition/city" className="rounded-lg border border-white/15 px-4 py-2.5 text-xs font-bold text-[#E4E8DE] hover:bg-white/5">City League</Link>
      </header>

      {loading && <StateMessage title="Checking match session" />}
      {loadError && <StateMessage tone="error" title="Competition unavailable" detail={loadError} />}
      {!loading && !loadError && session && (
        <>
          {liveMatch ? (
            <section className="overflow-hidden rounded-2xl border border-[#B7DD7A]/35 bg-[radial-gradient(ellipse_at_50%_0%,rgba(183,221,122,.16),transparent_55%),#121B19]">
              <div className="flex items-center justify-between border-b border-white/[0.08] px-5 py-4">
                <p className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.18em] text-[#B7DD7A]"><span className="h-2 w-2 animate-pulse rounded-full bg-[#B7DD7A]" />Live match session</p>
                <span className="rounded-full border border-[#B7DD7A]/25 px-2.5 py-1 text-[9px] font-bold uppercase text-[#B7DD7A]">In progress</span>
              </div>
              <div className="grid gap-5 p-6 text-center sm:grid-cols-[1fr_auto_1fr] sm:items-center sm:p-10">
                <div><p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#91A098]">Home</p><p className="mt-2 font-display text-2xl font-bold text-[#F0EEE7]">{liveTeams?.home}</p></div>
                <div className="font-display text-2xl font-black text-[#B7DD7A]">{liveMatch.home_score ?? '—'} : {liveMatch.away_score ?? '—'}</div>
                <div><p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#91A098]">Away</p><p className="mt-2 font-display text-2xl font-bold text-[#F0EEE7]">{liveTeams?.away}</p></div>
              </div>
              <div className="flex flex-wrap items-center justify-center gap-2 border-t border-white/[0.08] px-5 py-3 text-xs text-[#A7B2A9]">
                <Clock3 size={14} className="text-[#B7DD7A]" /> Session began {new Date(liveMatch.kickoff_at).toLocaleString()}
                {session.session_ends_at && <span>· scheduled to end {new Date(session.session_ends_at).toLocaleTimeString()}</span>}
              </div>
              <p className="px-5 pb-4 text-center text-[10px] text-[#748078]">{liveMatch.status === 'completed' ? 'Full time · match report saved' : 'Kickoff reached · the match engine is preparing this fixture.'}</p>
            </section>
          ) : (
            <div className="rounded-2xl border border-dashed border-[#34423C] bg-[#121B19] p-6 text-center sm:p-8">
              <Swords size={23} className="mx-auto text-[#748078]" />
              <h2 className="mt-3 font-display text-xl font-bold text-[#E4E8DE]">No live match</h2>
              <p className="mt-1 text-sm text-[#91A098]">The competition will appear here when a scheduled fixture reaches kickoff.</p>
            </div>
          )}

          <div className="grid gap-5 lg:grid-cols-[1.05fr_0.95fr]">
            <Panel className="p-5">
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-2"><Swords size={17} className="text-[#B7DD7A]" /><h2 className="font-display text-lg font-bold text-[#F0EEE7]">Scheduled fixtures</h2></div>
                <span className="font-mono text-xs text-[#91A098]">{upcoming.length}</span>
              </div>
              {upcoming.length === 0 ? (
                <p className="mt-4 rounded-lg border border-dashed border-white/10 p-4 text-sm text-[#91A098]">No upcoming fixtures have been scheduled.</p>
              ) : (
                <ul className="mt-4 space-y-2">
                  {upcoming.map((match) => {
                    const detail = matchDetails[match.id]
                    return (
                      <li key={match.id} className="rounded-lg border border-white/[0.07] bg-[#0E1715] p-3.5">
                        <div className="flex flex-wrap items-center justify-between gap-3">
                          <div><p className="text-sm font-bold text-[#E4E8DE]">{fixtureLabel(match)}</p><p className="mt-1 text-[10px] text-[#91A098]">{new Date(match.kickoff_at).toLocaleString()}</p></div>
                          <div className="flex items-center gap-2">
                            <span className="rounded-full border border-white/10 px-2.5 py-1 text-[9px] font-bold uppercase text-[#A7B2A9]">{match.status}</span>
                            <button type="button" onClick={() => void toggleMatchDetails(match.id)} className="rounded-md border border-[#B7DD7A]/20 px-2.5 py-1.5 text-[10px] font-bold text-[#B7DD7A]">
                              {detailLoadingId === match.id ? 'Loading…' : detail ? 'Hide details' : 'Preparation & prediction'}
                            </button>
                          </div>
                        </div>
                        {detail && <MatchDetail match={detail} />}
                      </li>
                    )
                  })}
                </ul>
              )}
              {detailError && <MessageNotice message={detailError} tone="error" />}
            </Panel>

            <Panel className="p-5">
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-2"><Clock3 size={17} className="text-[#B7DD7A]" /><h2 className="font-display text-lg font-bold text-[#F0EEE7]">Recent results</h2></div>
                <span className="font-mono text-xs text-[#91A098]">{recentResults.length}</span>
              </div>
              {recentResults.length === 0 ? (
                <p className="mt-4 rounded-lg border border-dashed border-white/10 p-4 text-sm text-[#91A098]">Completed results and match reports will appear here.</p>
              ) : (
                <ul className="mt-4 space-y-3">
                  {recentResults.map((match) => {
                    const players = match.match_report?.player_stats ?? match.player_stats ?? []
                    const leaders = players.filter((player) => player.goals > 0 || player.assists > 0).slice(0, 3)
                    const events = match.match_report?.events ?? match.events ?? []
                    const detail = matchDetails[match.id]
                    return (
                      <li key={match.id} className="rounded-lg border border-white/[0.07] bg-[#0E1715] p-3.5">
                        <div className="flex flex-wrap items-center justify-between gap-3">
                          <div>
                            <p className="text-xs font-bold text-[#E4E8DE]">{fixtureLabel(match)}</p>
                            <p className="mt-1 text-[10px] text-[#91A098]">{new Date(match.kickoff_at).toLocaleDateString()}</p>
                          </div>
                          <span className="font-mono text-lg font-black text-[#B7DD7A]">{match.home_score ?? 0} — {match.away_score ?? 0}</span>
                        </div>
                        <div className="mt-2 flex justify-end">
                          <button type="button" onClick={() => void toggleMatchDetails(match.id)} className="rounded-md border border-[#B7DD7A]/20 px-2.5 py-1.5 text-[10px] font-bold text-[#B7DD7A]">
                            {detailLoadingId === match.id ? 'Loading…' : detail ? 'Hide full report' : 'Full match report'}
                          </button>
                        </div>
                        {leaders.length > 0 && (
                          <p className="mt-2 border-t border-white/[0.06] pt-2 text-[10px] text-[#91A098]">
                            {leaders.map((player) => `${player.player_name}${player.goals ? ` ${player.goals}G` : ''}${player.assists ? ` ${player.assists}A` : ''}`).join(' · ')}
                          </p>
                        )}
                        {events.length > 0 && <p className="mt-2 text-[10px] text-[#91A098]">{events.length} match events recorded</p>}
                        {detail && <MatchDetail match={detail} />}
                      </li>
                    )
                  })}
                </ul>
              )}
              {detailError && <MessageNotice message={detailError} tone="error" />}
            </Panel>

            <Panel className="p-5">
              <div className="flex items-center gap-2"><CalendarClock size={17} className="text-[#B7DD7A]" /><h2 className="font-display text-lg font-bold text-[#F0EEE7]">Schedule a friendly</h2></div>
              <p className="mt-2 text-xs leading-5 text-[#91A098]">Friendlies are separate from the official seven-day league season and do not affect standings.</p>
              {session.scheduling_allowed ? (
                <form onSubmit={scheduleMatch} className="mt-4 space-y-3">
                  <label className="block text-xs font-semibold text-[#C8D1C8]">Opponent
                    <input required maxLength={100} value={opponentName} onChange={(event) => setOpponentName(event.target.value)} className="mt-1.5 w-full rounded-lg border border-[#34423C] bg-[#0A1211] px-3 py-2.5 text-sm text-white outline-none focus:border-[#B7DD7A]" placeholder="Club name" />
                  </label>
                  <label className="block text-xs font-semibold text-[#C8D1C8]">Kickoff
                    <input required type="datetime-local" min={minimumKickoff} value={kickoffAt} onChange={(event) => setKickoffAt(event.target.value)} className="mt-1.5 w-full rounded-lg border border-[#34423C] bg-[#0A1211] px-3 py-2.5 text-sm text-white outline-none focus:border-[#B7DD7A]" />
                  </label>
                  {formError && <MessageNotice message={formError} tone="error" />}
                  {notice && <MessageNotice message={notice} tone="success" />}
                  <button type="submit" disabled={submitting} className="w-full rounded-lg bg-[#B7DD7A] px-4 py-2.5 text-xs font-bold text-[#172019] hover:bg-[#C8E895] disabled:opacity-50">{submitting ? 'Scheduling…' : 'Schedule fixture'}</button>
                </form>
              ) : (
                <div className="mt-4 rounded-lg border border-[#D19A61]/25 bg-[#201b15] p-4">
                  <p className="text-sm font-bold text-[#D9B986]">Scheduling is locked</p>
                  <p className="mt-1 text-xs leading-5 text-[#B8A88D]">A match session is currently active. You can schedule again when the session ends.</p>
                </div>
              )}
            </Panel>
          </div>
        </>
      )}
    </section>
  )
}

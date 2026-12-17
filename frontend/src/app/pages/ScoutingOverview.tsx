import { FormEvent, useCallback, useEffect, useMemo, useState } from 'react'
import { MessageNotice } from '../../components/common/MessageModal'
import { PlayerPortrait } from '../../components/common/PlayerPortrait'
import { ArrowRight, CalendarClock, Clock3, Eye, EyeOff, Search, ShieldCheck, Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useApi } from '../../hooks/useApi'
import { api } from '../../services/api'
import { formatScoutingDate, getLocalTimezoneLabel } from '../../services/date'

interface Player {
  id: number
  first_name: string
  last_name: string
  age: number
  nationality: string
  current_ability: number
  positions: { position: string; is_primary: boolean }[]
}

interface WindowRecord {
  id: number
  starts_at: string
  ends_at: string
}

interface WindowStatus {
  is_open: boolean
  current_window: WindowRecord | null
  next_window: WindowRecord | null
}

interface Identity {
  role: string
}

function formatCountdown(target: string | null, now: number) {
  if (!target) return null
  const remaining = Math.max(0, Date.parse(target) - now)
  const seconds = Math.floor(remaining / 1000)
  const days = Math.floor(seconds / 86_400)
  const hours = Math.floor((seconds % 86_400) / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  const rest = seconds % 60
  return {
    days,
    clock: [hours, minutes, rest].map((part) => String(part).padStart(2, '0')).join(':'),
  }
}

function localDateTimeMinimum() {
  return new Date(Date.now() - new Date().getTimezoneOffset() * 60_000)
    .toISOString()
    .slice(0, 16)
}

export function ScoutingOverview() {
  const { data: identity } = useApi<Identity>('/auth/me')
  const [windowStatus, setWindowStatus] = useState<WindowStatus | null>(null)
  const [players, setPlayers] = useState<Player[]>([])
  const [watchlistIds, setWatchlistIds] = useState<number[]>([])
  const [upcomingWindows, setUpcomingWindows] = useState<WindowRecord[]>([])
  const [now, setNow] = useState(Date.now())
  const [loadingWindow, setLoadingWindow] = useState(true)
  const [loadingPlayers, setLoadingPlayers] = useState(false)
  const [windowError, setWindowError] = useState('')
  const [playersError, setPlayersError] = useState('')
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(1)
  const [busyPlayerId, setBusyPlayerId] = useState<number | null>(null)
  const [message, setMessage] = useState('')
  const [scheduleStart, setScheduleStart] = useState('')
  const [scheduleEnd, setScheduleEnd] = useState('')
  const [scheduling, setScheduling] = useState(false)
  const [scheduleError, setScheduleError] = useState('')
  const [minimumStart] = useState(localDateTimeMinimum)
  const pageSize = 24
  const isAdmin = identity?.role === 'admin'

  const refreshWindow = useCallback(async () => {
    try {
      const status = await api.get<WindowStatus>('/scouting/window')
      setWindowStatus(status)
      setWindowError('')
    } catch (reason) {
      setWindowError(reason instanceof Error ? reason.message : 'Unable to load scouting period.')
    } finally {
      setLoadingWindow(false)
    }
  }, [])

  const refreshUpcomingWindows = useCallback(async () => {
    if (!isAdmin) return
    try {
      setUpcomingWindows(await api.get<WindowRecord[]>('/scouting/windows'))
    } catch (reason) {
      setScheduleError(reason instanceof Error ? reason.message : 'Unable to load scheduled periods.')
    }
  }, [isAdmin])

  useEffect(() => {
    void refreshWindow()
    const timer = window.setInterval(() => {
      setNow(Date.now())
      void refreshWindow()
    }, 15_000)
    return () => window.clearInterval(timer)
  }, [refreshWindow])

  useEffect(() => {
    let active = true
    api.get<Player[]>('/scouting/watchlist')
      .then((saved) => active && setWatchlistIds(saved.map((player) => player.id)))
      .catch((reason: Error) => active && setMessage(reason.message))
    return () => { active = false }
  }, [])

  useEffect(() => {
    void refreshUpcomingWindows()
  }, [refreshUpcomingWindows])

  useEffect(() => {
    if (!windowStatus?.is_open) {
      setPlayers([])
      setLoadingPlayers(false)
      return
    }
    let active = true
    setLoadingPlayers(true)
    api.get<Player[]>('/scouting/players')
      .then((available) => {
        if (active) {
          setPlayers(available)
          setPlayersError('')
          setPage(1)
        }
      })
      .catch((reason: Error) => active && setPlayersError(reason.message))
      .finally(() => active && setLoadingPlayers(false))
    return () => { active = false }
  }, [windowStatus?.is_open])

  const filteredPlayers = useMemo(() => {
    const normalized = query.trim().toLowerCase()
    if (!normalized) return players
    return players.filter((player) => {
      const name = `${player.first_name} ${player.last_name}`.toLowerCase()
      return name.includes(normalized)
        || player.nationality.toLowerCase().includes(normalized)
        || player.positions.some((position) => position.position.toLowerCase().includes(normalized))
    })
  }, [players, query])
  const pageCount = Math.max(1, Math.ceil(filteredPlayers.length / pageSize))
  const visiblePlayers = filteredPlayers.slice((page - 1) * pageSize, page * pageSize)
  const countdownTarget = windowStatus?.is_open
    ? windowStatus.current_window?.ends_at ?? null
    : windowStatus?.next_window?.starts_at ?? null
  const countdown = formatCountdown(countdownTarget, now)

  async function addPlayer(playerId: number) {
    setBusyPlayerId(playerId)
    setMessage('')
    try {
      await api.post<Player>(`/scouting/watchlist/${playerId}`, {})
      setWatchlistIds((ids) => ids.includes(playerId) ? ids : [...ids, playerId])
      setMessage('Player added to My Scouts.')
    } catch (reason) {
      setMessage(reason instanceof Error ? reason.message : 'Unable to add this player to My Scouts.')
    } finally {
      setBusyPlayerId(null)
    }
  }

  async function scheduleWindow(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setScheduling(true)
    setScheduleError('')
    try {
      await api.post<WindowRecord>('/scouting/windows', {
        starts_at: new Date(scheduleStart).toISOString(),
        ends_at: new Date(scheduleEnd).toISOString(),
      })
      setScheduleStart('')
      setScheduleEnd('')
      await Promise.all([refreshWindow(), refreshUpcomingWindows()])
    } catch (reason) {
      setScheduleError(reason instanceof Error ? reason.message : 'Unable to schedule the scouting period.')
    } finally {
      setScheduling(false)
    }
  }

  async function removeWindow(windowId: number) {
    setScheduleError('')
    try {
      await api.delete(`/scouting/windows/${windowId}`)
      await Promise.all([refreshWindow(), refreshUpcomingWindows()])
    } catch (reason) {
      setScheduleError(reason instanceof Error ? reason.message : 'Unable to remove the scouting period.')
    }
  }

  return (
    <section className="mx-auto max-w-7xl space-y-6">
      <header className="relative overflow-hidden rounded-2xl border border-[#34423C] bg-[radial-gradient(ellipse_at_80%_0%,rgba(183,221,122,.16),transparent_38%),linear-gradient(125deg,#17211f,#111918_62%,#12231b)] p-6 sm:p-8">
        <div className="absolute -right-12 -top-20 h-64 w-64 rounded-full border border-white/[0.06]" />
        <div className="relative flex flex-wrap items-end justify-between gap-6">
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.23em] text-[#B7DD7A]">Recruitment room · talent access</p>
            <h1 className="mt-2 font-display text-4xl font-bold tracking-tight text-[#F0EEE7]">Scouting Overview</h1>
            <p className="mt-2 max-w-xl text-sm leading-6 text-[#A7B2A9]">
              The full player pool opens only during the admin-scheduled scouting period. Your saved watchlist remains yours between windows.
            </p>
          </div>
          <Link to="/scouting/scouts" className="inline-flex items-center gap-2 rounded-lg border border-white/15 bg-black/10 px-4 py-2.5 text-sm font-bold text-white transition hover:bg-white/10">
            My Scouts <ArrowRight size={15} />
          </Link>
        </div>
      </header>

      {windowError && <MessageNotice message={windowError} tone="error" />}
      {loadingWindow && <div className="rounded-xl border border-[#34423C] bg-[#121B19] p-5 text-sm text-[#A7ABB6]">Checking scouting period…</div>}

      {!loadingWindow && !windowError && windowStatus && (
        <section className={`grid gap-5 rounded-2xl border p-5 sm:grid-cols-[1fr_auto] sm:items-center sm:p-7 ${windowStatus.is_open ? 'border-[#B7DD7A]/30 bg-[#17211b]' : 'border-[#D19A61]/25 bg-[#201b15]'}`}>
          <div className="flex items-start gap-4">
            <div className={`mt-0.5 rounded-xl p-3 ${windowStatus.is_open ? 'bg-[#B7DD7A]/10 text-[#B7DD7A]' : 'bg-[#D19A61]/10 text-[#D9B986]'}`}>
              {windowStatus.is_open ? <Eye size={21} /> : <EyeOff size={21} />}
            </div>
            <div>
              <p className={`text-[10px] font-bold uppercase tracking-[0.18em] ${windowStatus.is_open ? 'text-[#B7DD7A]' : 'text-[#D9B986]'}`}>
                {windowStatus.is_open ? 'Scouting period open' : 'Scouting period closed'}
              </p>
              <h2 className="mt-1 font-display text-2xl font-bold text-[#F0EEE7]">
                {windowStatus.is_open ? 'Player access is live' : 'The scouting period is over'}
              </h2>
              {windowStatus.is_open && windowStatus.current_window ? (
                (() => {
                  const closes = formatScoutingDate(windowStatus.current_window.ends_at)
                  return (
                    <div className="mt-2 flex flex-wrap items-center gap-2 text-sm text-[#A7B2A9]">
                      <span>Closes</span>
                      <span className="rounded-md border border-[#B7DD7A]/15 bg-[#B7DD7A]/[0.06] px-2 py-1 font-mono text-xs font-bold text-[#D3E5BC]">{closes.weekday} · {closes.date} · {closes.time}</span>
                      <span className="text-[10px] text-[#82908C]">{getLocalTimezoneLabel()}</span>
                    </div>
                  )
                })()
              ) : windowStatus.next_window ? (
                (() => {
                  const opens = formatScoutingDate(windowStatus.next_window.starts_at)
                  return (
                    <div className="mt-2 flex flex-wrap items-center gap-2 text-sm text-[#A7B2A9]">
                      <span>Next access</span>
                      <span className="rounded-md border border-[#D9B986]/15 bg-[#D9B986]/[0.06] px-2 py-1 font-mono text-xs font-bold text-[#E5CFA4]">{opens.weekday} · {opens.date} · {opens.time}</span>
                      <span className="text-[10px] text-[#82908C]">{getLocalTimezoneLabel()}</span>
                    </div>
                  )
                })()
              ) : (
                <p className="mt-1 text-sm text-[#A7B2A9]">An administrator has not scheduled the next scouting period yet.</p>
              )}
            </div>
          </div>
          {countdown && (
            <div className="min-w-[180px] rounded-xl border border-white/[0.08] bg-black/20 px-5 py-3 text-center">
              <p className="flex items-center justify-center gap-1.5 text-[9px] font-bold uppercase tracking-[0.18em] text-[#9BA69F]">
                <Clock3 size={12} /> {windowStatus.is_open ? 'Window closes in' : 'Next window opens in'}
              </p>
              <p className="mt-1 font-mono text-2xl font-bold tabular-nums text-[#F0EEE7]">
                {countdown.days > 0 && <span>{countdown.days}d </span>}{countdown.clock}
              </p>
            </div>
          )}
        </section>
      )}

      {windowStatus?.is_open && (
        <section>
          <div className="mb-4 flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#B7DD7A]">Available talent</p>
              <h2 className="mt-1 font-display text-3xl font-bold">Player pool <span className="font-mono text-lg text-[#91A098]">{players.length}</span></h2>
            </div>
            <label className="relative block w-full sm:max-w-xs">
              <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#82908C]" />
              <input value={query} onChange={(event) => { setQuery(event.target.value); setPage(1) }} placeholder="Search name, nation or position" className="w-full rounded-lg border border-[#34423C] bg-[#121B19] py-2.5 pl-9 pr-3 text-sm text-white outline-none focus:border-[#B7DD7A]" />
            </label>
          </div>
          {message && <MessageNotice message={message} tone="success" />}
          {playersError && <MessageNotice message={playersError} tone="error" />}
          {loadingPlayers ? (
            <div className="rounded-xl border border-[#34423C] bg-[#121B19] p-5 text-sm text-[#A7ABB6]">Loading available players…</div>
          ) : filteredPlayers.length === 0 ? (
            <div className="rounded-xl border border-dashed border-[#34423C] bg-[#121B19] p-8 text-center text-sm text-[#91A098]">No players match this search.</div>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
              {visiblePlayers.map((player) => {
                const primary = player.positions.find((position) => position.is_primary)?.position ?? '—'
                const saved = watchlistIds.includes(player.id)
                return (
                  <article key={player.id} className="overflow-hidden rounded-xl border border-[#34423C] bg-[#121B19] transition hover:border-[#B7DD7A]/40">
                    <Link to={`/players/${player.id}`} className="block">
                      <PlayerPortrait playerId={player.id} firstName={player.first_name} lastName={player.last_name} className="aspect-[16/10] w-full bg-[#1B2925] object-cover" />
                      <div className="flex items-start justify-between gap-3 p-4 pb-2">
                        <div className="min-w-0">
                          <p className="truncate font-bold text-[#F0EEE7]">{player.first_name} {player.last_name}</p>
                          <p className="mt-1 text-xs text-[#91A098]">{player.nationality} · {player.age} years</p>
                        </div>
                        <span className="rounded-md border border-[#B7DD7A]/20 bg-[#B7DD7A]/[0.07] px-2 py-1 font-mono text-xs font-bold text-[#D3E5BC]">{primary}</span>
                      </div>
                    </Link>
                    <div className="flex items-center justify-between border-t border-white/[0.06] px-4 py-3">
                      <span className="text-xs text-[#91A098]">Ability <b className="ml-1 font-mono text-[#D9E5D2]">{player.current_ability}</b></span>
                      <button type="button" disabled={saved || busyPlayerId === player.id} onClick={() => void addPlayer(player.id)} className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-[11px] font-bold ${saved ? 'bg-[#B7DD7A]/10 text-[#B7DD7A]' : 'bg-[#B7DD7A] text-[#172019] hover:bg-[#C8E895]'} disabled:cursor-default`}>
                        {saved ? <><ShieldCheck size={13} /> On watchlist</> : busyPlayerId === player.id ? 'Saving…' : 'Add to My Scouts'}
                      </button>
                    </div>
                  </article>
                )
              })}
            </div>
          )}
          {pageCount > 1 && (
            <div className="mt-5 flex items-center justify-center gap-3">
              <button type="button" disabled={page === 1} onClick={() => setPage((value) => Math.max(1, value - 1))} className="rounded-lg border border-[#34423C] px-3 py-2 text-xs font-bold disabled:opacity-40">Previous</button>
              <span className="font-mono text-xs text-[#91A098]">Page {page} / {pageCount}</span>
              <button type="button" disabled={page >= pageCount} onClick={() => setPage((value) => Math.min(pageCount, value + 1))} className="rounded-lg border border-[#34423C] px-3 py-2 text-xs font-bold disabled:opacity-40">Next</button>
            </div>
          )}
        </section>
      )}
    </section>
  )
}

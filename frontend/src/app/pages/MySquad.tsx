import { useEffect, useMemo, useState } from 'react'
import { MessageNotice } from '../../components/common/MessageModal'
import { PlayerPortrait } from '../../components/common/PlayerPortrait'
import { Check, ClipboardList, Save, Shield, Users, X } from 'lucide-react'
import { Link } from 'react-router-dom'
import { StateMessage } from '../../components/common/StateMessage'
import { useApi } from '../../hooks/useApi'
import { api } from '../../services/api'

interface SquadPlayer {
  id: number
  first_name: string
  last_name: string
  age: number
  nationality: string
  current_ability: number
  positions: { position: string; is_primary: boolean }[]
}

interface SquadPlan {
  formation: string
  tactic: string
  starting_player_ids: number[]
  substitute_player_ids: number[]
  updated_at: string | null
}

interface SquadData {
  organisation: { id: number; name: string; crest_style: string }
  players: SquadPlayer[]
  plan: SquadPlan
}

const formations = ['4-4-2', '4-3-3', '4-2-3-1', '3-5-2', '5-3-2'] as const
const tactics = [
  { value: 'balanced', label: 'Balanced' },
  { value: 'possession', label: 'Possession' },
  { value: 'high_press', label: 'High press' },
  { value: 'counter_attack', label: 'Counter attack' },
] as const

export function MySquad({ focus = 'all' }: { focus?: 'all' | 'tactics' }) {
  const { data, loading, error } = useApi<SquadData>('/squad')
  const [formation, setFormation] = useState<string>('4-3-3')
  const [tactic, setTactic] = useState<string>('balanced')
  const [startingIds, setStartingIds] = useState<number[]>([])
  const [substituteIds, setSubstituteIds] = useState<number[]>([])
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState('')
  const [saved, setSaved] = useState(false)
  const assignedIds = useMemo(() => new Set([...startingIds, ...substituteIds]), [startingIds, substituteIds])

  useEffect(() => {
    if (!data) return
    setFormation(data.plan.formation)
    setTactic(data.plan.tactic)
    setStartingIds(data.plan.starting_player_ids)
    setSubstituteIds(data.plan.substitute_player_ids)
  }, [data])

  const playerById = useMemo(
    () => new Map((data?.players ?? []).map((player) => [player.id, player])),
    [data?.players],
  )

  function addToLineup(playerId: number, destination: 'starting' | 'substitute') {
    setSaved(false)
    if (destination === 'starting') {
      if (startingIds.length < 11 && !assignedIds.has(playerId)) setStartingIds((ids) => [...ids, playerId])
    } else if (substituteIds.length < 7 && !assignedIds.has(playerId)) {
      setSubstituteIds((ids) => [...ids, playerId])
    }
  }

  function removeFromLineup(playerId: number) {
    setStartingIds((ids) => ids.filter((id) => id !== playerId))
    setSubstituteIds((ids) => ids.filter((id) => id !== playerId))
    setSaved(false)
  }

  async function savePlan() {
    setSaving(true)
    setSaveError('')
    setSaved(false)
    try {
      const plan = await api.put<SquadPlan>('/squad/plan', {
        formation,
        tactic,
        starting_player_ids: startingIds,
        substitute_player_ids: substituteIds,
      })
      setFormation(plan.formation)
      setTactic(plan.tactic)
      setStartingIds(plan.starting_player_ids)
      setSubstituteIds(plan.substitute_player_ids)
      setSaved(true)
    } catch (reason) {
      setSaveError(reason instanceof Error ? reason.message : 'Unable to save squad plan.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <section className="mx-auto max-w-7xl space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4 rounded-2xl border border-[#34423C] bg-[radial-gradient(ellipse_at_85%_0%,rgba(183,221,122,.14),transparent_38%),linear-gradient(125deg,#17211f,#111918_62%,#12231b)] p-6 sm:p-8">
        <div>
          <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#B7DD7A]">Squad management{data ? ` · ${data.organisation.name}` : ''}</p>
          <h1 className="mt-2 font-display text-4xl font-bold text-[#F0EEE7]">{focus === 'tactics' ? 'Tactics & Formation' : 'My Squad'}</h1>
          <p className="mt-2 text-sm text-[#A7B2A9]">Manage your roster, starting XI, substitutes and match approach.</p>
        </div>
        {focus === 'all' && <Link to="/players/tactics" className="rounded-lg border border-white/15 px-4 py-2.5 text-xs font-bold text-[#E4E8DE] hover:bg-white/5">Tactics & formation</Link>}
        {focus === 'tactics' && <Link to="/players/squad" className="rounded-lg border border-white/15 px-4 py-2.5 text-xs font-bold text-[#E4E8DE] hover:bg-white/5">Full squad management</Link>}
      </header>

      {loading && <StateMessage title="Loading your squad" />}
      {error && <StateMessage tone="error" title="Squad unavailable" detail={error} />}
      {!loading && !error && data && (
        <>
          <div className="grid gap-5 xl:grid-cols-[1.1fr_0.9fr]">
            <section className="rounded-2xl border border-[#34423C] bg-[#121B19] p-4 sm:p-5">
              <div className="flex flex-wrap items-end justify-between gap-3">
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#91A098]">Registered players</p>
                  <h2 className="mt-1 flex items-center gap-2 font-display text-xl font-bold text-[#F0EEE7]"><Users size={18} className="text-[#B7DD7A]" />Squad roster</h2>
                </div>
                <span className="font-mono text-xs text-[#91A098]">{data.players.length} players</span>
              </div>
              {data.players.length === 0 ? (
                <div className="mt-4 rounded-xl border border-dashed border-white/10 p-6 text-center">
                  <p className="text-sm text-[#A7B2A9]">No players are assigned to your organisation yet.</p>
                  <Link to="/players" className="mt-3 inline-flex rounded-lg bg-[#B7DD7A] px-4 py-2 text-xs font-bold text-[#172019]">Browse the Player Market</Link>
                </div>
              ) : (
                <div className="mt-4 grid gap-2 sm:grid-cols-2">
                  {data.players.map((player) => {
                    const primary = player.positions.find((position) => position.is_primary)?.position ?? '—'
                    const assignment = startingIds.includes(player.id) ? 'Starting XI' : substituteIds.includes(player.id) ? 'Substitute' : null
                    return (
                      <article key={player.id} className="flex min-w-0 items-center gap-3 rounded-xl border border-white/[0.07] bg-[#0E1715] p-2.5">
                        <Link to={`/players/${player.id}`} className="shrink-0">
                          <PlayerPortrait playerId={player.id} firstName={player.first_name} lastName={player.last_name} className="h-14 w-14 rounded-lg bg-[#1B2925] object-cover" />
                        </Link>
                        <div className="min-w-0 flex-1">
                          <Link to={`/players/${player.id}`} className="block truncate text-xs font-bold text-[#E4E8DE] hover:text-[#B7DD7A]">{player.first_name} {player.last_name}</Link>
                          <p className="mt-1 truncate text-[10px] text-[#91A098]">{primary} · {player.age} years · Ability {player.current_ability}</p>
                          {assignment && <span className="mt-1 inline-block rounded bg-[#B7DD7A]/10 px-1.5 py-0.5 text-[9px] font-bold text-[#B7DD7A]">{assignment}</span>}
                        </div>
                        {!assignment && (
                          <div className="flex shrink-0 flex-col gap-1">
                            <button type="button" disabled={startingIds.length >= 11} onClick={() => addToLineup(player.id, 'starting')} className="rounded bg-[#B7DD7A]/10 px-2 py-1 text-[9px] font-bold text-[#B7DD7A] hover:bg-[#B7DD7A]/20 disabled:opacity-40">Add XI</button>
                            <button type="button" disabled={substituteIds.length >= 7} onClick={() => addToLineup(player.id, 'substitute')} className="rounded bg-white/[0.05] px-2 py-1 text-[9px] font-bold text-[#C8D1C8] hover:bg-white/10 disabled:opacity-40">Sub</button>
                          </div>
                        )}
                      </article>
                    )
                  })}
                </div>
              )}
            </section>

            <section className="space-y-5">
              <div className="rounded-2xl border border-[#34423C] bg-[#121B19] p-4 sm:p-5">
                <div className="flex items-center gap-2"><ClipboardList size={17} className="text-[#B7DD7A]" /><h2 className="font-display text-xl font-bold text-[#F0EEE7]">Match plan</h2></div>
                <div className="mt-4 grid gap-3 sm:grid-cols-2">
                  <label className="text-[10px] font-bold uppercase tracking-[0.14em] text-[#91A098]">Formation
                    <select value={formation} onChange={(event) => { setFormation(event.target.value); setSaved(false) }} className="mt-1.5 w-full rounded-lg border border-[#34423C] bg-[#0A1211] px-3 py-2.5 text-sm font-semibold normal-case tracking-normal text-[#E4E8DE] outline-none focus:border-[#B7DD7A]">
                      {formations.map((value) => <option value={value} key={value}>{value}</option>)}
                    </select>
                  </label>
                  <label className="text-[10px] font-bold uppercase tracking-[0.14em] text-[#91A098]">Tactical approach
                    <select value={tactic} onChange={(event) => { setTactic(event.target.value); setSaved(false) }} className="mt-1.5 w-full rounded-lg border border-[#34423C] bg-[#0A1211] px-3 py-2.5 text-sm font-semibold normal-case tracking-normal text-[#E4E8DE] outline-none focus:border-[#B7DD7A]">
                      {tactics.map((option) => <option value={option.value} key={option.value}>{option.label}</option>)}
                    </select>
                  </label>
                </div>
              </div>

              <LineupPanel title="Starting XI" ids={startingIds} playerById={playerById} max={11} remove={removeFromLineup} />
              <LineupPanel title="Substitutes" ids={substituteIds} playerById={playerById} max={7} remove={removeFromLineup} />

              <div className="rounded-2xl border border-[#34423C] bg-[#121B19] p-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <p className="text-xs text-[#91A098]">Starting XI and bench choices are saved to your club.</p>
                  <button type="button" onClick={() => void savePlan()} disabled={saving} className="inline-flex items-center gap-2 rounded-lg bg-[#B7DD7A] px-4 py-2.5 text-xs font-bold text-[#172019] hover:bg-[#C8E895] disabled:opacity-50">
                    {saved ? <Check size={14} /> : <Save size={14} />}{saving ? 'Saving…' : saved ? 'Saved' : 'Save match plan'}
                  </button>
                </div>
                {saveError && <MessageNotice message={saveError} tone="error" />}
                {saved && <MessageNotice message="Squad plan saved successfully." tone="success" />}
                {data.plan.updated_at && <p className="mt-2 text-[10px] text-[#748078]">Last saved {new Date(data.plan.updated_at).toLocaleString()}</p>}
              </div>
            </section>
          </div>
        </>
      )}
    </section>
  )
}

function LineupPanel({
  title,
  ids,
  playerById,
  max,
  remove,
}: {
  title: string
  ids: number[]
  playerById: Map<number, SquadPlayer>
  max: number
  remove: (id: number) => void
}) {
  return (
    <div className="rounded-2xl border border-[#34423C] bg-[#121B19] p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-bold text-[#E4E8DE]">{title}</h3>
        <span className="font-mono text-[10px] text-[#91A098]">{ids.length}/{max}</span>
      </div>
      {ids.length === 0 ? (
        <p className="text-xs text-[#748078]">Add players from your roster.</p>
      ) : (
        <ol className="space-y-1.5">
          {ids.map((id, index) => {
            const player = playerById.get(id)
            if (!player) return null
            return (
              <li key={id} className="flex items-center gap-2 rounded-lg bg-[#0E1715] px-2.5 py-2">
                <span className="w-5 font-mono text-[10px] text-[#748078]">{String(index + 1).padStart(2, '0')}</span>
                <span className="min-w-0 flex-1 truncate text-xs font-semibold text-[#C8D1C8]">{player.first_name} {player.last_name}</span>
                <span className="font-mono text-[10px] text-[#B7DD7A]">{player.positions.find((position) => position.is_primary)?.position ?? '—'}</span>
                <button type="button" onClick={() => remove(id)} aria-label={`Remove ${player.first_name} ${player.last_name} from ${title}`} className="rounded p-1 text-[#748078] hover:bg-red-400/10 hover:text-red-200"><X size={13} /></button>
              </li>
            )
          })}
        </ol>
      )}
    </div>
  )
}

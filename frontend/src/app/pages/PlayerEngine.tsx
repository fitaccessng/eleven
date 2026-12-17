import { useEffect, useState } from 'react'
import { Activity, Cpu, Play, RefreshCw } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { StateMessage } from '../../components/common/StateMessage'
import { api } from '../../services/api'

interface Player {
  id: number
  first_name: string
  last_name: string
  age: number
  nationality: string
  current_ability: number
}

interface EngineRun {
  player_id: number
  saved: boolean
  report: {
    engines: Record<string, unknown>
  }
}

export function PlayerEngine() {
  const { playerId } = useParams()
  const [player, setPlayer] = useState<Player | null>(null)
  const [run, setRun] = useState<EngineRun | null>(null)
  const [loading, setLoading] = useState(true)
  const [running, setRunning] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    setLoading(true)
    Promise.all([
      api.get<Player>(`/players/${playerId}`),
      api.get<{ engines: Record<string, unknown> }>(`/players/${playerId}/engine`).catch(() => ({ engines: {} })),
    ]).then(([playerData, report]) => {
      if (!active) return
      setPlayer(playerData)
      setRun({ player_id: playerData.id, saved: true, report })
      setError('')
    }).catch((reason: unknown) => {
      if (!active) return
      setError(reason instanceof Error ? reason.message : 'Unable to load player engine data')
    }).finally(() => active && setLoading(false))
    return () => { active = false }
  }, [playerId])

  async function runAll() {
    setRunning(true)
    setError('')
    try {
      const result = await api.post<EngineRun>(`/players/${playerId}/engine/run-all`, {})
      setRun(result)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to run player engines')
    } finally {
      setRunning(false)
    }
  }

  const allowedEngines = new Set([
    'ability', 'attributes', 'career', 'development', 'fatigue', 'fitness', 'form',
    'injuries', 'match_engine_integration', 'match_rating', 'morale', 'performance',
    'performance_calculator', 'personality_effects', 'player_lifecycle', 'player_validation',
    'potential', 'positions', 'progression', 'recovery', 'retirement', 'training', 'valuation',
  ])
  const engineEntries = Object.entries(run?.report?.engines ?? {}).filter(([name]) => allowedEngines.has(name))

  return (
    <section className="mx-auto max-w-6xl space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4 rounded-2xl border border-[#34423C] bg-[radial-gradient(ellipse_at_85%_0%,rgba(183,221,122,.14),transparent_38%),linear-gradient(125deg,#17211f,#111918_62%,#12231b)] p-6 sm:p-8">
        <div>
          <p className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.2em] text-[#B7DD7A]"><Cpu size={14} />Player engine</p>
          <h1 className="mt-2 font-display text-4xl font-bold text-[#F0EEE7]">Engine Analysis</h1>
          {player && <p className="mt-2 text-sm text-[#A7B2A9]">{player.first_name} {player.last_name} · EQ-{String(player.id).padStart(4, '0')} · {player.nationality} · Age {player.age}</p>}
        </div>
        <div className="flex flex-wrap gap-2">
          {player && <Link to={`/players/${player.id}`} className="rounded-lg border border-white/15 px-4 py-2.5 text-xs font-bold text-[#E4E8DE] hover:bg-white/5">Player Details</Link>}
          <button type="button" onClick={() => void runAll()} disabled={running} className="inline-flex items-center gap-2 rounded-lg bg-[#B7DD7A] px-4 py-2.5 text-xs font-bold text-[#172019] disabled:opacity-50">
            {running ? <RefreshCw size={14} className="animate-spin" /> : <Play size={14} />}{running ? 'Running engines…' : 'Run All Engines'}
          </button>
        </div>
      </header>

      {loading && <StateMessage title="Loading player engine report" />}
      {error && <StateMessage tone="error" title="Engine unavailable" detail={error} />}

      {run && (
        <section className="overflow-hidden rounded-2xl border border-[#34423C] bg-[#121B19]">
          <div className="grid grid-cols-[minmax(150px,0.55fr)_1fr] border-b border-white/[0.07] bg-white/[0.035] px-4 py-3 text-[10px] font-bold uppercase tracking-[0.14em] text-[#91A098]">
            <span>Engine</span><span>Saved output</span>
          </div>
          <div className="divide-y divide-white/[0.06]">
            {engineEntries.map(([name, value]) => (
              <div key={name} className="grid gap-2 px-4 py-3 md:grid-cols-[minmax(150px,0.55fr)_1fr] md:items-start">
                <div className="flex items-center gap-2 pt-1"><Activity size={13} className="text-[#B7DD7A]" /><span className="text-xs font-bold capitalize text-[#E4E8DE]">{name.replaceAll('_', ' ')}</span></div>
                <div className="min-w-0 overflow-x-auto rounded-lg border border-white/[0.05] bg-[#0E1715] p-3">
                  <pre className="whitespace-pre-wrap break-words font-mono text-[11px] leading-5 text-[#C8D1C8]">{JSON.stringify(value, null, 2)}</pre>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </section>
  )
}

import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { MessageNotice } from '../../components/common/MessageModal'
import { Building2, Cpu, Image, RefreshCw, Shield, Users } from 'lucide-react'
import { StateMessage } from '../../components/common/StateMessage'
import { api } from '../../services/api'

interface AdminOverview {
  identity: { subject: string; role: string }
  counts: { users: number; organisations: number; players: number }
  portrait_generation: {
    running: boolean
    total: number
    generated: number
    pending: number
    succeeded: number
    failed: number
    attempted: number
    queued: number
    job_type: string | null
    current_player_id: number | null
    errors: { player_id: number; message: string }[]
  }
  scouting_windows: { id: number; starts_at: string; ends_at: string; created_by: string }[]
}

export function AdminDashboard() {
  const [data, setData] = useState<AdminOverview | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [startsAt, setStartsAt] = useState('')
  const [endsAt, setEndsAt] = useState('')
  const [notice, setNotice] = useState('')
  const [engineModal, setEngineModal] = useState(false)
  const [enginePlayerId, setEnginePlayerId] = useState('')
  const portraitProgress = data?.portrait_generation.queued
    ? Math.min(
        100,
        Math.round(
          ((data.portrait_generation.succeeded + data.portrait_generation.failed) /
            data.portrait_generation.queued) * 100,
        ),
      )
    : 0

  const refresh = useCallback(async () => {
    try {
      setData(await api.get<AdminOverview>('/admin/overview'))
      setError('')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to load the admin dashboard')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void refresh()
    const timer = window.setInterval(() => void refresh(), 10_000)
    return () => window.clearInterval(timer)
  }, [refresh])

  async function generatePortraits() {
    setNotice('')
    try {
      await api.post('/admin/portraits/generate-missing', {})
      setNotice('Portrait generation started.')
      await refresh()
    } catch (reason) {
      setNotice(reason instanceof Error ? reason.message : 'Unable to start portrait generation')
    }
  }

  async function submitWindow(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setNotice('')
    try {
      await api.post('/scouting/windows', {
        starts_at: new Date(startsAt).toISOString(),
        ends_at: new Date(endsAt).toISOString(),
      })
      setStartsAt('')
      setEndsAt('')
      setNotice('Scouting window scheduled.')
      await refresh()
    } catch (reason) {
      setNotice(reason instanceof Error ? reason.message : 'Unable to schedule the scouting window')
    }
  }

  async function runPlayerEngine(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!enginePlayerId) return
    const parsed = Number(enginePlayerId)
    if (!Number.isInteger(parsed) || parsed < 1) {
      setNotice('Enter a valid Player ID.')
      return
    }
    try {
      await api.post(`/players/${parsed}/engine/run-all`, {})
      setNotice(`All engines ran and saved for player EQ-${String(parsed).padStart(4, '0')}.`)
      setEngineModal(false)
    } catch (reason) {
      setNotice(reason instanceof Error ? reason.message : 'Unable to run player engines')
    }
  }

  async function removeWindow(windowId: number) {
    try {
      await api.delete(`/scouting/windows/${windowId}`)
      await refresh()
    } catch (reason) {
      setNotice(reason instanceof Error ? reason.message : 'Unable to remove the scouting window')
    }
  }

  return (
    <section className="mx-auto max-w-7xl space-y-6">
      <header className="rounded-2xl border border-[#34423C] bg-[radial-gradient(ellipse_at_85%_0%,rgba(183,221,122,.14),transparent_38%),linear-gradient(125deg,#17211f,#111918_62%,#12231b)] p-6 sm:p-8">
        <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#B7DD7A]">Authenticated system control</p>
        <h1 className="mt-2 font-display text-4xl font-bold text-[#F0EEE7]">Admin Dashboard</h1>
        <p className="mt-2 text-sm text-[#A7B2A9]">Manage scouting availability, player portraits, and system activity.</p>
      </header>

      {loading && <StateMessage title="Loading admin data" />}
      {error && <StateMessage tone="error" title="Admin dashboard unavailable" detail={error} />}
      {notice && <MessageNotice message={notice} tone="success" />}

      {data && (
        <>
          <div className="grid gap-3 sm:grid-cols-3">
            <AdminMetric icon={<Users size={17} />} label="Users" value={data.counts.users} />
            <AdminMetric icon={<Building2 size={17} />} label="Organisations" value={data.counts.organisations} />
            <AdminMetric icon={<Shield size={17} />} label="Players" value={data.counts.players} />
          </div>

          <div className="grid gap-5 xl:grid-cols-[1fr_1fr]">
            <section className="rounded-2xl border border-[#34423C] bg-[#121B19] p-5">
              <div className="flex items-center gap-2"><Cpu size={17} className="text-[#B7DD7A]" /><h2 className="font-display text-xl font-bold">Player engine</h2></div>
              <p className="mt-2 text-xs leading-5 text-[#91A098]">Run and persist all approved engine outputs for one player. Results are stored by Player ID.</p>
              <button type="button" onClick={() => { setEnginePlayerId(''); setEngineModal(true) }} className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-lg bg-[#B7DD7A] px-4 py-2.5 text-xs font-bold text-[#172019]"><Cpu size={15} />Run player engines</button>
            </section>

            <section className="rounded-2xl border border-[#34423C] bg-[#121B19] p-5">
              <div className="flex items-center gap-2"><RefreshCw size={17} className="text-[#B7DD7A]" /><h2 className="font-display text-xl font-bold">Player portrait engine</h2></div>
              <p className="mt-2 text-xs text-[#91A098]">Uses Pollinations with FLUX.1 Schnell and controlled batches. Existing JPEG, PNG, and WebP portraits are preserved.</p>
              <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-4">
                <PortraitMetric label="Generated" value={data.portrait_generation.generated} />
                <PortraitMetric label="Pending" value={data.portrait_generation.pending} />
                <PortraitMetric label="Succeeded" value={data.portrait_generation.succeeded} />
                <PortraitMetric label="Failed" value={data.portrait_generation.failed} />
              </div>
              <button type="button" onClick={() => void generatePortraits()} disabled={data.portrait_generation.running} className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-lg bg-[#B7DD7A] px-4 py-2.5 text-xs font-bold text-[#172019] disabled:opacity-50">
                <Image size={15} />{data.portrait_generation.running ? 'Generation running…' : 'Generate missing portraits'}
              </button>
              {data.portrait_generation.job_type === 'batch' && data.portrait_generation.queued > 0 && <div className="mt-3 space-y-2" aria-live="polite"><div className="flex justify-between gap-3 text-xs"><span className="text-[#C8D1C8]">Batch progress</span><span className="tabular-nums text-[#91A098]">{data.portrait_generation.succeeded + data.portrait_generation.failed}/{data.portrait_generation.queued} · {portraitProgress}%</span></div><div role="progressbar" aria-label="Portrait generation progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={portraitProgress} className="h-2 overflow-hidden rounded-full bg-white/10"><div className="h-full rounded-full bg-[#B7DD7A] transition-[width] duration-500" style={{ width: `${portraitProgress}%` }} /></div><p className="text-xs text-[#91A098]">Attempted {data.portrait_generation.attempted}{data.portrait_generation.running && data.portrait_generation.current_player_id ? ` · Processing player #${data.portrait_generation.current_player_id}` : data.portrait_generation.running ? ' · Waiting for next player' : ''}</p></div>}
              {!!data.portrait_generation.errors.length && <ul className="mt-3 space-y-1 border-t border-[#34423C] pt-3">{data.portrait_generation.errors.slice(-3).reverse().map((item, index) => <li key={`${item.player_id}-${index}`} className="text-xs leading-5 text-red-300"><span className="font-semibold">Player #{item.player_id}:</span> {item.message}</li>)}</ul>}
            </section>

            <section className="rounded-2xl border border-[#34423C] bg-[#121B19] p-5">
              <h2 className="font-display text-xl font-bold">Schedule scouting window</h2>
              <form onSubmit={submitWindow} className="mt-4 grid gap-3 sm:grid-cols-2">
                <label className="text-xs font-semibold text-[#C8D1C8]">Opens
                  <input required type="datetime-local" value={startsAt} onChange={(event) => setStartsAt(event.target.value)} className="mt-1.5 w-full rounded-lg border border-[#34423C] bg-[#0A1211] px-3 py-2.5 text-sm text-white" />
                </label>
                <label className="text-xs font-semibold text-[#C8D1C8]">Closes
                  <input required type="datetime-local" value={endsAt} onChange={(event) => setEndsAt(event.target.value)} className="mt-1.5 w-full rounded-lg border border-[#34423C] bg-[#0A1211] px-3 py-2.5 text-sm text-white" />
                </label>
                <button type="submit" className="rounded-lg bg-[#B7DD7A] px-4 py-2.5 text-xs font-bold text-[#172019] sm:col-span-2">Schedule window</button>
              </form>
            </section>
          </div>

          <section className="rounded-2xl border border-[#34423C] bg-[#121B19] p-5">
            <h2 className="font-display text-xl font-bold">All scouting windows</h2>
            {data.scouting_windows.length === 0 ? (
              <p className="mt-3 text-sm text-[#91A098]">No scouting windows are scheduled.</p>
            ) : (
              <ul className="mt-3 space-y-2">
                {data.scouting_windows.map((window) => (
                  <li key={window.id} className="flex items-center justify-between gap-3 rounded-lg border border-white/[0.07] bg-[#0E1715] p-3">
                    <div><p className="text-xs font-semibold text-[#E4E8DE]">{new Date(window.starts_at).toLocaleString()}</p><p className="mt-1 text-[10px] text-[#91A098]">Until {new Date(window.ends_at).toLocaleString()}</p></div>
                    <button type="button" onClick={() => void removeWindow(window.id)} className="rounded-md border border-white/10 px-2.5 py-1.5 text-[10px] font-bold text-[#C8D1C8]">Remove</button>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}

      {engineModal && (
        <div className="fixed inset-0 z-[80] flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setEngineModal(false) }}>
          <section role="dialog" aria-modal="true" aria-labelledby="engine-modal-title" className="w-full max-w-sm rounded-2xl border border-[#34423C] bg-[#121B19] p-5 shadow-2xl">
            <div className="flex items-start justify-between gap-3">
              <div><p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#B7DD7A]">Player engine</p><h2 id="engine-modal-title" className="mt-1 font-display text-xl font-bold text-[#F0EEE7]">Run all engines</h2></div>
              <button type="button" onClick={() => setEngineModal(false)} aria-label="Close engine modal" className="rounded-lg border border-white/10 px-2 py-1 text-sm text-[#A7B2A9]">×</button>
            </div>
            <form onSubmit={runPlayerEngine} className="mt-5 space-y-4">
              <label className="block text-xs font-bold uppercase tracking-[0.12em] text-[#91A098]">Player ID
                <input required type="number" min="1" value={enginePlayerId} onChange={(event) => setEnginePlayerId(event.target.value)} placeholder="Example: 1" className="mt-2 w-full rounded-lg border border-[#34423C] bg-[#0A1211] px-3 py-2.5 text-sm text-[#F0EEE7] outline-none focus:border-[#B7DD7A]" />
              </label>
              <div className="flex justify-end gap-2">
                <button type="button" onClick={() => setEngineModal(false)} className="rounded-lg border border-white/10 px-4 py-2.5 text-xs font-bold text-[#C8D1C8]">Cancel</button>
                <button type="submit" className="rounded-lg bg-[#B7DD7A] px-4 py-2.5 text-xs font-bold text-[#172019]">Run Engines</button>
              </div>
            </form>
          </section>
        </div>
      )}
    </section>
  )
}

function AdminMetric({ icon, label, value }: { icon: ReactNode; label: string; value: number }) {
  return <article className="rounded-xl border border-[#34423C] bg-[#121B19] p-4"><p className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-wider text-[#91A098]">{icon}{label}</p><p className="mt-3 font-mono text-2xl font-bold text-[#E4E8DE]">{value}</p></article>
}

function PortraitMetric({ label, value }: { label: string; value: number }) {
  return <div className="rounded-lg bg-[#0E1715] p-3"><p className="text-[9px] font-bold uppercase text-[#748078]">{label}</p><p className="mt-1 font-mono text-lg font-bold text-[#E4E8DE]">{value}</p></div>
}

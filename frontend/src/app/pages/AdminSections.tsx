import { useEffect, useState, type FormEvent } from 'react'
import { MessageNotice } from '../../components/common/MessageModal'
import { PlayerPortrait } from '../../components/common/PlayerPortrait'
import { Building2, Landmark, Shield, Users, X } from 'lucide-react'
import { Link } from 'react-router-dom'
import { StateMessage } from '../../components/common/StateMessage'
import { api } from '../../services/api'
import { formatUsdAmount } from '../../services/currency'
import { useCurrency } from '../../hooks/useCurrency'

interface AdminUser { id: number; subject: string; email: string; role: string; preferred_currency: string; organisation_id: number | null; organisation_name: string | null; organisation_city: string | null; organisation_country: string | null; roster_count: number; watchlist_count: number; session_count: number }
interface AdminUserDetail extends Omit<AdminUser, 'role' | 'organisation_id' | 'organisation_name' | 'organisation_city' | 'organisation_country' | 'roster_count' | 'session_count'> {
  organisation: { id: number; name: string; city: string | null; country: string | null; level: number; reputation: number; cash_balance_usd: number; scout_credits: number; roster_count: number } | null
  sessions: { id: number; expires_at: string }[]
}
interface AdminOrganisation { id: number; name: string; city: string | null; country: string | null; level: number; reputation: number; cash_balance_usd: number; scout_credits: number }
interface AdminPlayer { id: number; first_name: string; last_name: string; age: number; nationality: string; current_ability: number; organisation_id: number | null }
interface AdminPlayerDetail extends AdminPlayer {
  preferred_foot: string
  reputation: number
  contract_years: number
  portrait_url: string | null
  attributes: Record<string, number> | null
  positions?: { position: string; familiarity: number; is_primary: boolean }[] | null
  styles?: { style: string; suitability: number }[] | null
  potential: { true_potential: number; estimated_potential: number; development_curve: string } | null
  development: Record<string, number | boolean | string> | null
  career: { appearances: number; goals: number; assists: number; awards: string[]; achievements: string[]; clubs: string[]; retired: boolean } | null
  valuation?: { market_value_usd: number; development_trajectory: string } | null
  engine_report: { engines: Record<string, unknown> } | null
  engine_runs?: { engine: string; output: unknown; created_at?: string }[] | null
}
interface EconomyData {
  base_currency: string
  total_club_cash_usd: number
  total_scout_credits: number
  organisations: { id: number; name: string; city?: string | null; country?: string | null; cash_balance_usd: number; scout_credits: number }[]
  transactions: { id: number; organisation_id: number; amount_usd: number; category: string; description: string; created_at: string }[]
}

export function AdminUsers() {
  const [data, setData] = useState<AdminUser[] | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [pendingDelete, setPendingDelete] = useState<AdminUser | null>(null)
  const [deleting, setDeleting] = useState(false)
  const [selectedUser, setSelectedUser] = useState<AdminUserDetail | null>(null)
  const [userActionBusy, setUserActionBusy] = useState(false)
  const [search, setSearch] = useState('')
  useEffect(() => { api.get<AdminUser[]>('/admin/users').then(setData).catch((reason: unknown) => setError(reason instanceof Error ? reason.message : 'Unable')).finally(() => setLoading(false)) }, [])
  if (loading) return <StateMessage title="Loading users" />
  if (error && !data) return <StateMessage tone="error" title="Users unavailable" detail={error} />
  async function deleteUser(userId: number) {
    setDeleting(true)
    setError('')
    try {
      await api.delete(`/admin/users/${userId}`)
      setData((current) => (current ?? []).filter((user) => user.id !== userId))
      setPendingDelete(null)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to delete user')
    } finally {
      setDeleting(false)
    }
  }

  async function viewUser(userId: number) {
    setError('')
    try {
      setSelectedUser(await api.get<AdminUserDetail>(`/admin/users/${userId}`))
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to load account details')
    }
  }

  async function revokeSessions() {
    if (!selectedUser) return
    setUserActionBusy(true)
    setError('')
    try {
      await api.post(`/admin/users/${selectedUser.id}/sessions/revoke`, {})
      setSelectedUser({ ...selectedUser, sessions: [] })
      setData((current) => (current ?? []).map((user) => user.id === selectedUser.id ? { ...user, session_count: 0 } : user))
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to revoke account sessions')
    } finally {
      setUserActionBusy(false)
    }
  }

  const filteredUsers = (data ?? []).filter((user) =>
    `${user.email} ${user.subject} ${user.organisation_name ?? ''} ${user.id}`.toLowerCase().includes(search.toLowerCase()),
  )

  return (
    <section className="space-y-5">
      <Header title="User Management" subtitle="Registered accounts, account currency, organisation ownership and safe account removal." icon={<Users size={18} />} />
      {error && <MessageNotice message={error} tone="error" />}
      <label className="block max-w-sm text-xs font-bold text-slate-400">Search accounts
        <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Email, organisation or account ID" className="mt-2 w-full rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white outline-none focus:border-[#B7DD7A]" />
      </label>
      <div className="overflow-x-auto rounded-2xl border border-white/[0.07] bg-[#0d1318]">
        <table className="w-full min-w-[850px] text-left"><thead><tr className="border-b border-white/[0.07] text-[9px] uppercase tracking-wider text-slate-600"><th className="px-4 py-3">ID</th><th className="px-4 py-3">Account</th><th className="px-4 py-3">Organisation</th><th className="px-4 py-3">Squad</th><th className="px-4 py-3">Watchlist</th><th className="px-4 py-3">Currency</th><th className="px-4 py-3 text-right">Actions</th></tr></thead><tbody>
          {filteredUsers.map((user) => <tr key={user.id} className="border-b border-white/[0.05] text-xs text-slate-300 last:border-0"><td className="px-4 py-3 font-mono">{user.id}</td><td className="px-4 py-3"><p className="font-bold text-white">{user.email}</p><p className="mt-1 text-[10px] text-slate-600">{user.subject}</p></td><td className="px-4 py-3">{user.organisation_name ? <><p className="font-semibold">{user.organisation_name}</p><p className="mt-1 text-[10px] text-slate-600">{user.organisation_city}, {user.organisation_country}</p></> : 'No organisation'}</td><td className="px-4 py-3 font-mono">{user.roster_count}</td><td className="px-4 py-3 font-mono">{user.watchlist_count}</td><td className="px-4 py-3 font-mono">{user.preferred_currency}</td><td className="px-4 py-3 text-right"><div className="inline-flex gap-2"><button type="button" onClick={() => void viewUser(user.id)} className="rounded-md border border-[#B7DD7A]/20 px-2.5 py-1.5 text-[10px] font-bold text-[#B7DD7A]">View details</button><button type="button" disabled={['admin', 'super_admin'].includes(user.role)} onClick={() => setPendingDelete(user)} className="rounded-md border border-red-400/20 px-2.5 py-1.5 text-[10px] font-bold text-red-300 disabled:opacity-40">{['admin', 'super_admin'].includes(user.role) ? 'Protected' : 'Delete'}</button></div></td></tr>)}
        </tbody></table>
        {!filteredUsers.length && <p className="p-5 text-center text-xs text-slate-500">No accounts match your search.</p>}
      </div>
      {selectedUser && <div className="fixed inset-0 z-[80] flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget && !userActionBusy) setSelectedUser(null) }}><section role="dialog" aria-modal="true" aria-labelledby="account-detail-title" className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-white/[0.08] bg-[#0d1318] p-5 shadow-2xl"><div className="flex items-start justify-between"><div><p className="text-[9px] font-bold uppercase tracking-widest text-[#B7DD7A]">Account dossier · #{selectedUser.id}</p><h2 id="account-detail-title" className="mt-1 font-display text-2xl font-black">{selectedUser.email}</h2><p className="mt-1 text-xs text-slate-500">{selectedUser.subject}</p></div><button type="button" onClick={() => setSelectedUser(null)} aria-label="Close dialog" className="p-1 text-slate-500 hover:text-white"><X size={16} /></button></div>
        <div className="mt-5 grid gap-3 sm:grid-cols-3"><PlayerMetric label="Display currency" value={selectedUser.preferred_currency} /><PlayerMetric label="Watchlisted players" value={selectedUser.watchlist_count} /><PlayerMetric label="Active sessions" value={selectedUser.sessions.length} /></div>
        <section className="mt-5 rounded-xl border border-white/[0.07] bg-[#090d12]/65 p-4"><h3 className="text-sm font-black text-white">Organisation</h3>{selectedUser.organisation ? <div className="mt-3 grid gap-3 sm:grid-cols-2"><p className="text-xs text-slate-400">Club <span className="font-bold text-white">{selectedUser.organisation.name}</span></p><p className="text-xs text-slate-400">Location <span className="font-bold text-white">{selectedUser.organisation.city}, {selectedUser.organisation.country}</span></p><p className="text-xs text-slate-400">Squad <span className="font-mono font-bold text-white">{selectedUser.organisation.roster_count} players</span></p><p className="text-xs text-slate-400">Level / reputation <span className="font-mono font-bold text-white">{selectedUser.organisation.level} / {selectedUser.organisation.reputation}</span></p><p className="text-xs text-slate-400">Cash <span className="font-mono font-bold text-white">{formatUsdAmount(selectedUser.organisation.cash_balance_usd, 'USD')}</span></p><p className="text-xs text-slate-400">Scout Credits <span className="font-mono font-bold text-white">{selectedUser.organisation.scout_credits.toLocaleString()} SC</span></p></div> : <p className="mt-2 text-xs text-slate-500">This account is not linked to an organisation.</p>}</section>
        <section className="mt-4 rounded-xl border border-white/[0.07] bg-[#090d12]/65 p-4"><div className="flex flex-wrap items-center justify-between gap-3"><div><h3 className="text-sm font-black text-white">Login sessions</h3><p className="mt-1 text-[10px] text-slate-500">Revoking sessions signs the account out on all devices.</p></div><button type="button" disabled={userActionBusy || !selectedUser.sessions.length} onClick={() => void revokeSessions()} className="rounded-lg border border-amber-300/20 px-3 py-2 text-[10px] font-bold text-amber-200 disabled:opacity-40">{userActionBusy ? 'Revoking…' : 'Revoke all sessions'}</button></div><div className="mt-3 divide-y divide-white/[0.05]">{selectedUser.sessions.map((session) => <p key={session.id} className="py-2 text-[10px] text-slate-400">Session #{session.id} · expires {new Date(session.expires_at).toLocaleString()}</p>)}{!selectedUser.sessions.length && <p className="py-2 text-[10px] text-slate-500">No active login sessions.</p>}</div></section>
        {error && <MessageNotice message={error} tone="error" />}
      </section></div>}
      {pendingDelete && <div className="fixed inset-0 z-[80] flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget && !deleting) setPendingDelete(null) }}><section role="dialog" aria-modal="true" aria-labelledby="delete-user-title" className="w-full max-w-md rounded-2xl border border-white/[0.08] bg-[#0d1318] p-5 shadow-2xl"><div className="flex items-start justify-between"><div><p className="text-[9px] font-bold uppercase tracking-widest text-red-300">Permanent action</p><h2 id="delete-user-title" className="mt-1 font-display text-xl font-black">Delete account?</h2></div><button type="button" disabled={deleting} onClick={() => setPendingDelete(null)} aria-label="Close dialog" className="p-1 text-slate-500 hover:text-white"><X size={16} /></button></div><p className="mt-4 text-sm text-slate-400">This will remove <span className="font-bold text-white">{pendingDelete.email}</span> from user management. This cannot be undone.</p>{error && <MessageNotice message={error} tone="error" />}<div className="mt-5 flex justify-end gap-2"><button type="button" disabled={deleting} onClick={() => setPendingDelete(null)} className="rounded-lg border border-white/10 px-3 py-2 text-xs text-slate-300">Cancel</button><button type="button" disabled={deleting} onClick={() => void deleteUser(pendingDelete.id)} className="rounded-lg bg-red-400 px-3 py-2 text-xs font-black text-[#241112] disabled:opacity-50">{deleting ? 'Deleting…' : 'Delete account'}</button></div></section></div>}
    </section>
  )
}

export function AdminOrganisations() {
  const [data, setData] = useState<AdminOrganisation[] | null>(null)
  const { currency } = useCurrency()
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [editing, setEditing] = useState<AdminOrganisation | null>(null)
  const [city, setCity] = useState('')
  const [country, setCountry] = useState('')
  const [saving, setSaving] = useState(false)
  useEffect(() => { api.get<AdminOrganisation[]>('/admin/organisations').then(setData).catch((reason: unknown) => setError(reason instanceof Error ? reason.message : 'Unable')).finally(() => setLoading(false)) }, [])
  if (loading) return <StateMessage title="Loading organisations" />
  if (error && !data) return <StateMessage tone="error" title="Organisations unavailable" detail={error} />
  async function saveOrganisation(event: FormEvent) {
    event.preventDefault()
    if (!editing) return
    setSaving(true)
    setError('')
    try {
      const updated = await api.put<AdminOrganisation>(`/admin/organisations/${editing.id}`, { city: city.trim(), country: country.trim() })
      setData((current) => (current ?? []).map((item) => item.id === editing.id ? { ...item, city: updated.city, country: updated.country } : item))
      setEditing(null)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to update organisation')
    } finally {
      setSaving(false)
    }
  }

  return (
    <section className="space-y-5"><Header title="Organisation Management" subtitle="Locations, reputation, levels, cash and Scout Credits" icon={<Building2 size={18} />} /><div className="overflow-x-auto rounded-2xl border border-white/[0.07] bg-[#0d1318]"><table className="w-full min-w-[900px] text-left"><thead><tr className="border-b border-white/[0.07] text-[9px] uppercase tracking-wider text-slate-600"><th className="px-4 py-3">ID</th><th className="px-4 py-3">Organisation</th><th className="px-4 py-3">Location</th><th className="px-4 py-3">Level</th><th className="px-4 py-3">Reputation</th><th className="px-4 py-3">Cash</th><th className="px-4 py-3">Scout Credits</th><th className="px-4 py-3 text-right">Actions</th></tr></thead><tbody>{(data ?? []).map((club) => <tr key={club.id} className="border-b border-white/[0.05] text-xs text-slate-300 last:border-0"><td className="px-4 py-3 font-mono">{club.id}</td><td className="px-4 py-3 font-bold text-white">{club.name}</td><td className="px-4 py-3">{club.city}, {club.country}</td><td className="px-4 py-3 font-mono">{club.level}</td><td className="px-4 py-3 font-mono">{club.reputation}</td><td className="px-4 py-3 font-mono">{formatUsdAmount(club.cash_balance_usd, currency)}</td><td className="px-4 py-3 font-mono">{club.scout_credits.toLocaleString()} SC</td><td className="px-4 py-3 text-right"><button type="button" onClick={() => { setEditing(club); setCity(club.city ?? ''); setCountry(club.country ?? '') }} className="rounded-md border border-[#B7DD7A]/20 px-2.5 py-1.5 text-[10px] font-bold text-[#B7DD7A]">Edit location</button></td></tr>)}</tbody></table></div>
      {editing && <div className="fixed inset-0 z-[80] flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget && !saving) setEditing(null) }}><form onSubmit={saveOrganisation} role="dialog" aria-modal="true" aria-labelledby="edit-org-title" className="w-full max-w-md rounded-2xl border border-white/[0.08] bg-[#0d1318] p-5 shadow-2xl"><div className="flex items-start justify-between"><div><p className="text-[9px] font-bold uppercase tracking-widest text-[#B7DD7A]">Organisation profile</p><h2 id="edit-org-title" className="mt-1 font-display text-xl font-black">Edit location</h2><p className="mt-1 text-xs text-slate-500">{editing.name}</p></div><button type="button" disabled={saving} onClick={() => setEditing(null)} aria-label="Close dialog" className="p-1 text-slate-500 hover:text-white"><X size={16} /></button></div><div className="mt-4 grid gap-3"><label className="text-xs text-slate-400">City<input required value={city} onChange={(event) => setCity(event.target.value)} className="mt-1.5 w-full rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white" /></label><label className="text-xs text-slate-400">Country<input required value={country} onChange={(event) => setCountry(event.target.value)} className="mt-1.5 w-full rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white" /></label></div>{error && <MessageNotice message={error} tone="error" />}<div className="mt-5 flex justify-end gap-2"><button type="button" disabled={saving} onClick={() => setEditing(null)} className="rounded-lg border border-white/10 px-3 py-2 text-xs text-slate-300">Cancel</button><button type="submit" disabled={saving} className="rounded-lg bg-[#B7DD7A] px-3 py-2 text-xs font-black text-[#172019] disabled:opacity-50">{saving ? 'Saving…' : 'Save location'}</button></div></form></div>}
    </section>
  )
}

export function AdminPlayers() {
  const [data, setData] = useState<AdminPlayer[] | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [selectedPlayer, setSelectedPlayer] = useState<AdminPlayerDetail | null>(null)
  const [search, setSearch] = useState('')

  useEffect(() => {
    api.get<AdminPlayer[]>('/admin/players')
      .then(setData)
      .catch((reason: unknown) => setError(reason instanceof Error ? reason.message : 'Unable'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <StateMessage title="Loading players" />
  if (error && !data) return <StateMessage tone="error" title="Players unavailable" detail={error} />

  async function openPlayer(playerId: number) {
    setError('')
    try {
      setSelectedPlayer(await api.get<AdminPlayerDetail>(`/admin/players/${playerId}`))
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to load player')
    }
  }

  const visiblePlayers = (data ?? []).filter((player) =>
    `${player.first_name} ${player.last_name} ${player.nationality} ${player.id}`.toLowerCase().includes(search.toLowerCase()),
  )

  return (
    <section className="space-y-5">
      <Header title="Player Management" subtitle="Player database, scouting reports, attributes, potential, development and market valuation." icon={<Shield size={18} />} />
      {error && <MessageNotice message={error} tone="error" />}
      <label className="block max-w-sm text-xs font-bold text-slate-400">Find a player
        <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Name, nationality or player ID" className="mt-2 w-full rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white outline-none focus:border-[#B7DD7A]" />
      </label>
      <div className="overflow-x-auto rounded-2xl border border-white/[0.07] bg-[#0d1318]">
        <table className="w-full min-w-[820px] text-left">
          <thead><tr className="border-b border-white/[0.07] text-[9px] uppercase tracking-wider text-slate-600"><th className="px-4 py-3">Player ID</th><th className="px-4 py-3">Name</th><th className="px-4 py-3">Nation</th><th className="px-4 py-3">Age</th><th className="px-4 py-3">Ability</th><th className="px-4 py-3">Organisation</th><th className="px-4 py-3 text-right">Actions</th></tr></thead>
          <tbody>{visiblePlayers.map((player) => (
            <tr key={player.id} className="border-b border-white/[0.05] text-xs text-slate-300 last:border-0">
              <td className="px-4 py-3 font-mono">EQ-{String(player.id).padStart(4, '0')}</td>
              <td className="px-4 py-3 font-bold text-white">{player.first_name} {player.last_name}</td>
              <td className="px-4 py-3">{player.nationality}</td>
              <td className="px-4 py-3 font-mono">{player.age}</td>
              <td className="px-4 py-3 font-mono text-[#B7DD7A]">{player.current_ability}</td>
              <td className="px-4 py-3">{player.organisation_id ? `Club ${player.organisation_id}` : 'Free agent'}</td>
              <td className="px-4 py-3 text-right"><button type="button" onClick={() => void openPlayer(player.id)} className="rounded-md border border-[#B7DD7A]/20 px-2.5 py-1.5 text-[10px] font-bold text-[#B7DD7A]">View details</button></td>
            </tr>
          ))}</tbody>
        </table>
        {!visiblePlayers.length && <p className="p-5 text-center text-xs text-slate-500">No players match this search.</p>}
      </div>

      {selectedPlayer && (
        <div className="fixed inset-0 z-[80] flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setSelectedPlayer(null) }}>
          <section role="dialog" aria-modal="true" aria-labelledby="player-admin-detail" className="max-h-[92vh] w-full max-w-5xl overflow-y-auto rounded-2xl border border-white/[0.08] bg-[#0d1318] shadow-2xl">
            <header className="sticky top-0 z-10 flex items-start justify-between border-b border-white/[0.07] bg-[#0d1318]/95 px-5 py-4 backdrop-blur">
              <div><p className="text-[10px] font-bold uppercase tracking-wider text-[#B7DD7A]">Confidential player report · EQ-{String(selectedPlayer.id).padStart(4, '0')}</p><h2 id="player-admin-detail" className="mt-1 font-display text-2xl font-black">{selectedPlayer.first_name} {selectedPlayer.last_name}</h2></div>
              <button type="button" onClick={() => setSelectedPlayer(null)} aria-label="Close player report" className="rounded-lg border border-white/10 p-2 text-slate-400 hover:text-white"><X size={16} /></button>
            </header>
            <div className="space-y-5 p-5">
              <div className="grid gap-4 lg:grid-cols-[200px_1fr]">
                <div className="relative min-h-52 overflow-hidden rounded-xl border border-white/[0.08] bg-[radial-gradient(circle_at_50%_25%,rgba(183,221,122,.16),transparent_60%),#090d12]">
                  <span className="absolute inset-0 grid place-items-center font-display text-5xl font-black text-[#B7DD7A]/30">{selectedPlayer.first_name[0]}{selectedPlayer.last_name[0]}</span>
                  <PlayerPortrait playerId={selectedPlayer.id} firstName={selectedPlayer.first_name} lastName={selectedPlayer.last_name} className="relative z-[1] h-full min-h-52 w-full object-cover object-top" />
                </div>
                <div className="space-y-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div><p className="text-sm font-bold text-white">{selectedPlayer.nationality} · Age {selectedPlayer.age} · {selectedPlayer.preferred_foot} foot</p><p className="mt-1 text-xs text-slate-500">{selectedPlayer.organisation_id ? `Organisation ${selectedPlayer.organisation_id}` : 'Free agent'} · {selectedPlayer.contract_years} year contract</p></div>
                    <Link to={`/admin/engine?playerId=${selectedPlayer.id}`} className="rounded-lg border border-[#B7DD7A]/25 px-3 py-2 text-xs font-bold text-[#B7DD7A] hover:bg-[#B7DD7A]/10">Open engine analysis</Link>
                  </div>
                  <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                    <PlayerMetric label="Current ability" value={selectedPlayer.current_ability} />
                    <PlayerMetric label="True potential" value={selectedPlayer.potential?.true_potential ?? '—'} />
                    <PlayerMetric label="Market value" value={formatUsdAmount(selectedPlayer.valuation?.market_value_usd ?? 0, 'USD')} />
                    <PlayerMetric label="Reputation" value={`${selectedPlayer.reputation}/100`} />
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {(selectedPlayer.positions ?? []).map((position) => <span key={position.position} className={`rounded-md border px-2.5 py-1.5 text-[10px] font-bold ${position.is_primary ? 'border-[#B7DD7A]/30 bg-[#B7DD7A]/10 text-[#B7DD7A]' : 'border-white/[0.08] text-slate-400'}`}>{position.position} · {position.familiarity}</span>)}
                    {(selectedPlayer.styles ?? []).map((style) => <span key={style.style} className="rounded-md border border-white/[0.08] px-2.5 py-1.5 text-[10px] font-semibold text-slate-400">{style.style} · {style.suitability}</span>)}
                  </div>
                </div>
              </div>

              <div className="grid gap-5 lg:grid-cols-[1.4fr_0.8fr]">
                <section className="rounded-xl border border-white/[0.07] bg-[#090d12]/65 p-4">
                  <div className="flex items-center justify-between"><div><h3 className="text-sm font-black text-white">Technical & physical attributes</h3><p className="mt-1 text-[10px] text-slate-500">Stored scouting ratings · 1–100 scale</p></div><span className="font-mono text-lg font-black text-[#B7DD7A]">{selectedPlayer.current_ability}</span></div>
                  <div className="mt-4 grid gap-x-6 gap-y-3 sm:grid-cols-2">
                    {Object.entries(selectedPlayer.attributes ?? {}).map(([attribute, value]) => <div key={attribute}><div className="mb-1 flex justify-between text-[10px]"><span className="capitalize text-slate-400">{attribute.replaceAll('_', ' ')}</span><span className="font-mono font-bold text-slate-200">{value}</span></div><div className="h-1.5 overflow-hidden rounded-full bg-white/[0.06]"><div className={`h-full rounded-full ${value >= 75 ? 'bg-[#B7DD7A]' : value >= 60 ? 'bg-amber-300' : 'bg-slate-500'}`} style={{ width: `${Math.min(100, Math.max(0, value))}%` }} /></div></div>)}
                  </div>
                  {!selectedPlayer.attributes && <p className="mt-4 text-xs text-slate-500">Attributes have not been generated.</p>}
                </section>
                <div className="space-y-5">
                  <section className="rounded-xl border border-white/[0.07] bg-[#090d12]/65 p-4">
                    <h3 className="text-sm font-black text-white">Condition & development</h3>
                    <div className="mt-3 grid grid-cols-2 gap-2">{(['fitness', 'fatigue', 'form', 'morale', 'confidence', 'injury_days_remaining'] as const).map((field) => <div key={field} className="rounded-lg border border-white/[0.05] p-2.5"><p className="text-[9px] uppercase text-slate-600">{field.replaceAll('_', ' ')}</p><p className="mt-1 font-mono text-sm font-bold text-slate-200">{selectedPlayer.development?.[field] ?? '—'}</p></div>)}</div>
                    <p className="mt-3 text-[10px] text-slate-500">Trajectory: <span className="font-bold text-slate-300">{selectedPlayer.valuation?.development_trajectory ?? 'Not available'}</span></p>
                  </section>
                  <section className="rounded-xl border border-white/[0.07] bg-[#090d12]/65 p-4">
                    <h3 className="text-sm font-black text-white">Career record</h3>
                    <div className="mt-3 grid grid-cols-3 gap-2">{[['Appearances', selectedPlayer.career?.appearances], ['Goals', selectedPlayer.career?.goals], ['Assists', selectedPlayer.career?.assists]].map(([label, value]) => <div key={String(label)} className="rounded-lg border border-white/[0.05] p-2.5"><p className="text-[9px] uppercase text-slate-600">{label}</p><p className="mt-1 font-mono text-sm font-bold text-slate-200">{value ?? 0}</p></div>)}</div>
                  </section>
                </div>
              </div>
              <section className="rounded-xl border border-white/[0.07] bg-[#090d12]/65 p-4">
                <div className="flex flex-wrap justify-between gap-2"><div><h3 className="text-sm font-black text-white">Engine run history</h3><p className="mt-1 text-[10px] text-slate-500">Recent saved analysis outputs for this player.</p></div><span className="text-[10px] text-slate-500">{(selectedPlayer.engine_runs ?? []).length} runs</span></div>
                <div className="mt-3 flex flex-wrap gap-2">{(selectedPlayer.engine_runs ?? []).slice(0, 12).map((run, index) => <details key={`${run.engine}-${index}`} className="min-w-[140px] flex-1 rounded-lg border border-white/[0.06] p-2.5"><summary className="cursor-pointer text-[10px] font-bold capitalize text-[#B7DD7A]">{run.engine.replaceAll('_', ' ')}</summary><pre className="mt-2 max-h-40 overflow-auto whitespace-pre-wrap break-words text-[9px] leading-4 text-slate-400">{JSON.stringify(run.output, null, 2)}</pre></details>)}</div>
                {!(selectedPlayer.engine_runs ?? []).length && <p className="mt-3 text-xs text-slate-500">No engine runs saved yet.</p>}
              </section>
            </div>
          </section>
        </div>
      )}
    </section>
  )
}

export function AdminEconomy() {
  const [data, setData] = useState<EconomyData | null>(null)
  const { currency } = useCurrency()
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [organisationId, setOrganisationId] = useState('')
  const [cashDelta, setCashDelta] = useState('')
  const [creditDelta, setCreditDelta] = useState('')
  const [reasonText, setReasonText] = useState('')
  const [notice, setNotice] = useState('')
  const [saving, setSaving] = useState(false)
  const [organisationSearch, setOrganisationSearch] = useState('')
  async function refresh() {
    try {
      const [economy, organisations] = await Promise.all([
        api.get<EconomyData>('/admin/economy'),
        api.get<AdminOrganisation[]>('/admin/organisations'),
      ])
      setData({
        ...economy,
        organisations: organisations.map((organisation) => ({
          id: organisation.id,
          name: organisation.name,
          city: organisation.city,
          country: organisation.country,
          cash_balance_usd: organisation.cash_balance_usd,
          scout_credits: organisation.scout_credits,
        })),
        transactions: Array.isArray(economy.transactions) ? economy.transactions : [],
      })
      setError('')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to load economy')
    } finally {
      setLoading(false)
    }
  }
  useEffect(() => { void refresh() }, [])
  if (loading) return <StateMessage title="Loading economy" />
  if (error && !data) return <StateMessage tone="error" title="Economy unavailable" detail={error} />

  async function adjustEconomy(event: FormEvent) {
    event.preventDefault()
    const cash = Number(cashDelta || 0)
    const credits = Number(creditDelta || 0)
    if (!organisationId || (!cash && !credits) || !Number.isInteger(cash) || !Number.isInteger(credits) || !reasonText.trim()) {
      setError('Select an organisation, enter a whole-number adjustment and provide a reason.')
      return
    }
    setSaving(true)
    setError('')
    setNotice('')
    try {
      await api.post('/admin/economy/adjust', {
        organisation_id: Number(organisationId),
        cash_delta_usd: cash,
        scout_credit_delta: credits,
        reason: reasonText.trim(),
      })
      setCashDelta('')
      setCreditDelta('')
      setReasonText('')
      setNotice('Adjustment applied and recorded in the audit trail.')
      await refresh()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to adjust economy')
    } finally {
      setSaving(false)
    }
  }

  const visibleOrganisations = (data?.organisations ?? []).filter((organisation) =>
    `${organisation.id} ${organisation.name} ${organisation.city ?? ''} ${organisation.country ?? ''}`
      .toLowerCase()
      .includes(organisationSearch.toLowerCase()),
  )
  const organisationNames = new Map((data?.organisations ?? []).map((organisation) => [organisation.id, organisation.name]))

  return (
    <section className="space-y-5">
      <Header title="Economy Management" subtitle="USD remains the accounting base; Scout Credits are tracked separately." icon={<Landmark size={18} />} />
      <div className="grid gap-3 sm:grid-cols-2"><article className="rounded-2xl border border-white/[0.07] bg-[#0d1318] p-5"><p className="text-[10px] font-bold uppercase text-slate-500">Total club cash</p><p className="mt-2 font-mono text-2xl font-black">{formatUsdAmount(data?.total_club_cash_usd ?? 0, currency)}</p></article><article className="rounded-2xl border border-white/[0.07] bg-[#0d1318] p-5"><p className="flex items-center gap-2 text-[10px] font-bold uppercase text-slate-500"><Landmark size={14} />Total Scout Credits</p><p className="mt-2 font-mono text-2xl font-black">{(data?.total_scout_credits ?? 0).toLocaleString()} SC</p></article></div>
      <form onSubmit={adjustEconomy} className="rounded-2xl border border-white/[0.07] bg-[#0d1318] p-5">
        <h2 className="font-display text-lg font-black">Adjust club balance</h2><p className="mt-1 text-xs text-slate-500">Adjustments are deltas, not replacement balances. Every change requires a reason and is audited.</p>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <label className="text-xs font-bold text-slate-400 sm:col-span-2">Organisation<select required value={organisationId} onChange={(event) => setOrganisationId(event.target.value)} className="mt-2 w-full rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white"><option value="">Select organisation</option>{(data?.organisations ?? []).map((club) => <option key={club.id} value={club.id}>{club.name} · {formatUsdAmount(club.cash_balance_usd, 'USD')} · {club.scout_credits} SC</option>)}</select></label>
          <label className="text-xs font-bold text-slate-400">Cash adjustment (USD)<input type="number" step="1" value={cashDelta} onChange={(event) => setCashDelta(event.target.value)} placeholder="e.g. 25000 or -5000" className="mt-2 w-full rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white" /></label>
          <label className="text-xs font-bold text-slate-400">Scout Credit adjustment<input type="number" step="1" value={creditDelta} onChange={(event) => setCreditDelta(event.target.value)} placeholder="e.g. 100 or -25" className="mt-2 w-full rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white" /></label>
          <label className="text-xs font-bold text-slate-400 sm:col-span-2 xl:col-span-3">Reason<input required maxLength={160} value={reasonText} onChange={(event) => setReasonText(event.target.value)} placeholder="Prize correction, event reward, account recovery…" className="mt-2 w-full rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white" /></label>
          <button type="submit" disabled={saving} className="self-end rounded-lg bg-[#B7DD7A] px-4 py-2.5 text-xs font-black text-[#172019] disabled:opacity-50">{saving ? 'Applying…' : 'Apply adjustment'}</button>
        </div>
        {error && <MessageNotice message={error} tone="error" />}
        {notice && <MessageNotice message={notice} tone="success" />}
      </form>
      <label className="block max-w-sm text-xs font-bold text-slate-400">Find an organisation
        <input value={organisationSearch} onChange={(event) => setOrganisationSearch(event.target.value)} placeholder="Name, city or organisation ID" className="mt-2 w-full rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-2.5 text-sm text-white outline-none focus:border-[#B7DD7A]" />
      </label>
      <AdminTable title={`Organisation balances · ${data?.organisations.length ?? 0}`} subtitle="All clubs with their location, cash and separate Scout Credit balance" icon={<Landmark size={18} />} headers={['ID', 'Organisation', 'Location', 'Cash balance (USD)', 'Scout Credits']} rows={visibleOrganisations.map((club) => [String(club.id), club.name, [club.city, club.country].filter(Boolean).join(', ') || 'Location not set', formatUsdAmount(club.cash_balance_usd, 'USD'), `${club.scout_credits.toLocaleString()} SC`])} />
      <AdminTable title="Transaction records" subtitle="Recent cash ledger entries, including audited administrator adjustments" icon={<Landmark size={18} />} headers={['ID', 'Organisation', 'Category', 'Amount USD', 'Description', 'Created']} rows={(data?.transactions ?? []).map((transaction) => [String(transaction.id), organisationNames.get(transaction.organisation_id) ?? `Organisation ${transaction.organisation_id}`, transaction.category, formatUsdAmount(transaction.amount_usd, 'USD'), transaction.description, new Date(transaction.created_at).toLocaleString()])} />
    </section>
  )
}

function PlayerMetric({ label, value }: { label: string; value: string | number }) {
  return <article className="rounded-lg border border-white/[0.07] bg-[#090d12]/70 p-3"><p className="text-[9px] font-bold uppercase tracking-wider text-slate-600">{label}</p><p className="mt-1.5 font-mono text-base font-black text-white">{value}</p></article>
}
export function AdminTable({ title, subtitle, icon, headers, rows }: { title: string; subtitle: string; icon: React.ReactNode; headers: string[]; rows: string[][] }) {
  return <section className="space-y-5"><header className="flex items-center gap-3"><span className="grid h-10 w-10 place-items-center rounded-xl border border-[#B7DD7A]/20 bg-[#B7DD7A]/10 text-[#B7DD7A]">{icon}</span><div><p className="text-[10px] font-bold uppercase tracking-wider text-slate-600">Administration</p><h1 className="mt-1 font-display text-2xl font-black">{title}</h1><p className="text-xs text-slate-500">{subtitle}</p></div></header><div className="overflow-x-auto rounded-2xl border border-white/[0.07] bg-[#0d1318]"><table className="w-full min-w-[700px] text-left"><thead><tr className="border-b border-white/[0.07] text-[9px] uppercase tracking-wider text-slate-600">{headers.map((header) => <th key={header} className="px-4 py-3">{header}</th>)}</tr></thead><tbody>{rows.map((row, index) => <tr key={index} className="border-b border-white/[0.05] text-xs text-slate-300 last:border-0">{row.map((cell, cellIndex) => <td key={cellIndex} className="px-4 py-3">{cell}</td>)}</tr>)}</tbody></table>{rows.length === 0 && <p className="p-6 text-center text-sm text-slate-500">No records available</p>}</div></section>
}


function Header({ title, subtitle, icon }: { title: string; subtitle: string; icon: React.ReactNode }) {
  return <header className="flex items-center gap-3"><span className="grid h-10 w-10 place-items-center rounded-xl border border-[#B7DD7A]/20 bg-[#B7DD7A]/10 text-[#B7DD7A]">{icon}</span><div><p className="text-[10px] font-bold uppercase tracking-wider text-slate-600">Administration</p><h1 className="mt-1 font-display text-2xl font-black">{title}</h1><p className="text-xs text-slate-500">{subtitle}</p></div></header>
}

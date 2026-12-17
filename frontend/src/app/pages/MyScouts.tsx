import { useState } from 'react'
import { MessageNotice } from '../../components/common/MessageModal'
import { PlayerPortrait } from '../../components/common/PlayerPortrait'
import { ArrowRight, BookmarkCheck, Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import { StateMessage } from '../../components/common/StateMessage'
import { useApi } from '../../hooks/useApi'
import { api } from '../../services/api'

interface Player {
  id: number
  first_name: string
  last_name: string
  age: number
  nationality: string
  current_ability: number
  positions: { position: string; is_primary: boolean }[]
}

interface WindowStatus {
  is_open: boolean
  current_window: { starts_at: string; ends_at: string } | null
  next_window: { starts_at: string; ends_at: string } | null
}

export function MyScouts() {
  const { data: savedPlayers, loading, error } = useApi<Player[]>('/scouting/watchlist')
  const { data: scoutingWindow } = useApi<WindowStatus>('/scouting/window')
  const [removingId, setRemovingId] = useState<number | null>(null)
  const [removedIds, setRemovedIds] = useState<number[]>([])
  const [message, setMessage] = useState('')
  const remainingPlayers = savedPlayers?.filter((player) => !removedIds.includes(player.id)) ?? []

  async function removePlayer(playerId: number) {
    setRemovingId(playerId)
    setMessage('')
    try {
      await api.delete(`/scouting/watchlist/${playerId}`)
      setRemovedIds((ids) => [...ids, playerId])
      setMessage(`Player EQ-${String(playerId).padStart(4, '0')} removed from My Scouts.`)
    } catch (reason) {
      setMessage(reason instanceof Error ? reason.message : 'Unable to remove this player.')
    } finally {
      setRemovingId(null)
    }
  }

  return (
    <section className="mx-auto max-w-6xl space-y-6">
      <header className="relative overflow-hidden rounded-2xl border border-[#34423C] bg-[radial-gradient(ellipse_at_82%_0%,rgba(183,221,122,.14),transparent_38%),linear-gradient(125deg,#17211f,#111918_62%,#12231b)] p-6 sm:p-8">
        <div className="relative flex flex-wrap items-end justify-between gap-5">
          <div>
            <p className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.2em] text-[#B7DD7A]">
              <BookmarkCheck size={14} /> Personal shortlist
            </p>
            <h1 className="mt-2 font-display text-4xl font-bold tracking-tight text-[#F0EEE7]">My Scouts</h1>
            <p className="mt-2 max-w-xl text-sm leading-6 text-[#A7B2A9]">
              Players you have saved stay on your list after a scouting window closes.
            </p>
          </div>
          <Link to="/scouting" className="inline-flex items-center gap-2 rounded-lg border border-white/15 bg-black/10 px-4 py-2.5 text-sm font-bold text-white transition hover:bg-white/10">
            Scouting Overview <ArrowRight size={15} />
          </Link>
        </div>
      </header>

      {scoutingWindow && !scoutingWindow.is_open && (
        <div className="rounded-xl border border-[#D19A61]/25 bg-[#201b15] px-4 py-3 text-sm text-[#D9B986]">
          Scouting is closed. Your saved players remain available below.
        </div>
      )}
      {message && <MessageNotice message={message} tone="success" />}
      {loading && <StateMessage title="Loading your scouting list" />}
      {error && <StateMessage tone="error" title="Unable to load My Scouts" detail={error} />}
      {!loading && !error && remainingPlayers.length === 0 && (
        <div className="rounded-2xl border border-dashed border-[#34423C] bg-[#121B19] p-8 text-center">
          <p className="font-display text-xl font-bold text-[#E4E8DE]">Your shortlist is clear</p>
          <p className="mt-2 text-sm text-[#91A098]">Add players during an open scouting period and they will stay saved here.</p>
          <Link to="/scouting" className="mt-4 inline-flex items-center gap-2 rounded-lg bg-[#B7DD7A] px-4 py-2.5 text-sm font-bold text-[#172019]">
            View scouting period <ArrowRight size={15} />
          </Link>
        </div>
      )}
      {!loading && !error && remainingPlayers.length > 0 && (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {remainingPlayers.map((player) => {
            const primary = player.positions.find((position) => position.is_primary)?.position ?? '—'
            return (
              <article key={player.id} className="overflow-hidden rounded-xl border border-[#34423C] bg-[#121B19]">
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
                  <button type="button" disabled={removingId === player.id} onClick={() => void removePlayer(player.id)} className="inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-[11px] font-bold text-[#C5A6A1] hover:bg-red-400/10 hover:text-red-200 disabled:opacity-50">
                    <Trash2 size={13} /> {removingId === player.id ? 'Removing…' : 'Remove'}
                  </button>
                </div>
              </article>
            )
          })}
        </div>
      )}
    </section>
  )
}

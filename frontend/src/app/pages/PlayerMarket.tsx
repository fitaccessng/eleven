import { useState } from 'react'
import { Link } from 'react-router-dom'
import { PlayerPortrait } from '../../components/common/PlayerPortrait'
import { useApi } from '../../hooks/useApi'

interface PlayerPosition {
  position: string
  familiarity: number
  is_primary: boolean
}

interface Player {
  id: number
  first_name: string
  last_name: string
  age: number
  nationality: string
  preferred_foot: string
  current_ability: number
  portrait_url: string | null
  positions: PlayerPosition[]
}

export function PlayerMarket() {
  const { data: players, loading, error } = useApi<Player[]>('/players')
  const [page, setPage] = useState(1)
  const pageSize = 60

  return (
    <section className="mx-auto max-w-6xl">
      <div className="mb-5 flex items-end justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#21C76A]">Live player pool</p>
          <h1 className="mt-2 text-3xl font-bold">Player Market</h1>
        </div>
        {players && <p className="font-mono text-sm text-[#A7ABB6]">{players.length} players</p>}
      </div>

      {loading && <div className="rounded-xl border border-[#2C313A] bg-[#141C27] p-6 text-[#A7ABB6]">Loading players...</div>}
      {error && <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-6 text-red-300">{error}</div>}

      {!loading && !error && (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {players?.slice((page - 1) * pageSize, page * pageSize).map((player) => {
            const primary = player.positions.find((position) => position.is_primary)?.position ?? 'CM'
            return (
              <article key={player.id} className="rounded-xl border border-[#2C313A] bg-[#141C27] p-4">
                <PlayerPortrait playerId={player.id} firstName={player.first_name} lastName={player.last_name} className="mb-4 aspect-[16/10] w-full rounded-lg bg-[#1C2635] object-cover" />
                <div className="flex items-start justify-between">
                  <div>
                    <p className="font-bold">{player.first_name} {player.last_name}</p>
                    <p className="mt-1 text-xs text-[#A7ABB6]">{player.nationality} · {player.age} years</p>
                  </div>
                  <span className="rounded-md bg-[#21C76A] px-2 py-1 font-mono text-xs font-bold text-[#00210C]">{primary}</span>
                </div>
                <div className="mt-5 flex items-center justify-between border-t border-[#2C313A] pt-3">
                  <span className="text-xs text-[#A7ABB6]">Current ability</span>
                  <span className="font-mono text-lg font-bold text-[#21C76A]">{player.current_ability}</span>
                </div>
                <Link to={`/players/${player.id}`} className="mt-4 block w-full rounded-lg border border-[#21C76A] px-3 py-2 text-center text-sm font-bold text-[#21C76A] hover:bg-[#21C76A] hover:text-[#00210C]">
                  View more
                </Link>
              </article>
            )
          })}
          {(!players || players.length === 0) && (
            <div className="col-span-full rounded-xl border border-dashed border-[#2C313A] p-8 text-center text-[#A7ABB6]">No players are available.</div>
          )}
        </div>
      )}

      {players && players.length > pageSize && (
        <div className="mt-6 flex items-center justify-center gap-3">
          <button disabled={page === 1} onClick={() => setPage((value) => Math.max(1, value - 1))} className="rounded-lg border border-[#2C313A] px-4 py-2 text-sm font-bold disabled:opacity-40">Previous</button>
          <span className="font-mono text-sm text-[#A7ABB6]">Page {page} of {Math.ceil(players.length / pageSize)}</span>
          <button disabled={page * pageSize >= players.length} onClick={() => setPage((value) => value + 1)} className="rounded-lg border border-[#2C313A] px-4 py-2 text-sm font-bold disabled:opacity-40">Next</button>
        </div>
      )}
    </section>
  )
}

import { Link } from 'react-router-dom'
import { StateMessage } from '../../components/common/StateMessage'
import { PlayerPortraitGrid, type PortraitPlayer } from '../components/PlayerPortraitGrid'
import { useApi } from '../../hooks/useApi'

export function MyPlayers() {
  const { data: players, loading, error } = useApi<PortraitPlayer[]>('/players/mine')

  return (
    <section className="mx-auto max-w-6xl">
      <div className="mb-6 flex items-end justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#21C76A]">Club roster</p>
          <h1 className="mt-2 text-3xl font-bold">My Players</h1>
        </div>
        {players && <p className="font-mono text-sm text-[#A7ABB6]">{players.length} players</p>}
      </div>
      {loading && <StateMessage title="Loading your players" />}
      {error && <StateMessage tone="error" title="Roster unavailable" detail={error} />}
      {!loading && !error && (
        <>
          <PlayerPortraitGrid
            players={players ?? []}
            emptyMessage="Your organisation has no assigned players yet."
          />
          {players?.length === 0 && (
            <Link to="/players" className="mt-4 inline-flex rounded-lg bg-[#21C76A] px-4 py-2 text-sm font-bold text-[#00210C]">
              Discover players
            </Link>
          )}
        </>
      )}
    </section>
  )
}

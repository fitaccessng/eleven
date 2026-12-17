import { Link } from 'react-router-dom'
import { StateMessage } from '../../components/common/StateMessage'
import { PlayerPortraitGrid, type PortraitPlayer } from '../components/PlayerPortraitGrid'
import { useApi } from '../../hooks/useApi'

export function PlayerDiscovery() {
  const { data: players, loading, error } = useApi<PortraitPlayer[]>('/players')
  const prospects = [...(players ?? [])]
    .sort((first, second) => second.current_ability - first.current_ability)
    .slice(0, 12)

  return (
    <section className="mx-auto max-w-6xl">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#21C76A]">Scouting</p>
          <h1 className="mt-2 text-3xl font-bold">Player Discovery</h1>
          <p className="mt-2 text-sm text-[#A7ABB6]">Explore standout players from the live talent pool.</p>
        </div>
        <Link to="/players" className="rounded-lg bg-[#21C76A] px-4 py-2 text-sm font-bold text-[#00210C]">Open Player Market</Link>
      </div>
      {loading && <StateMessage title="Loading player prospects" />}
      {error && <StateMessage tone="error" title="Player discovery unavailable" detail={error} />}
      {!loading && !error && (
        <PlayerPortraitGrid
          players={prospects}
          emptyMessage="No players are available to discover yet."
        />
      )}
    </section>
  )
}

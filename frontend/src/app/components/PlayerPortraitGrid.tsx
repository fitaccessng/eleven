import { Link } from 'react-router-dom'
import { PlayerPortrait } from '../../components/common/PlayerPortrait'

export interface PortraitPlayer {
  id: number
  first_name: string
  last_name: string
  age: number
  nationality: string
  current_ability: number
  positions: { position: string; is_primary: boolean }[]
}

export function PlayerPortraitGrid({
  players,
  emptyMessage,
}: {
  players: PortraitPlayer[]
  emptyMessage: string
}) {
  if (players.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-[#2C313A] bg-[#141C27] p-8 text-center text-sm text-[#A7ABB6]">
        {emptyMessage}
      </div>
    )
  }

  return (
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
      {players.map((player) => {
        const primary = player.positions.find((position) => position.is_primary)?.position ?? 'CM'
        return (
          <Link
            to={`/players/${player.id}`}
            key={player.id}
            className="group overflow-hidden rounded-xl border border-[#2C313A] bg-[#141C27] transition hover:-translate-y-0.5 hover:border-[#21C76A]/60"
          >
            <PlayerPortrait
              playerId={player.id}
              firstName={player.first_name}
              lastName={player.last_name}
              className="aspect-[16/10] w-full bg-[#1C2635] object-cover"
            />
            <div className="flex items-start justify-between gap-3 p-4">
              <div className="min-w-0">
                <p className="truncate font-bold text-white">{player.first_name} {player.last_name}</p>
                <p className="mt-1 text-xs text-[#A7ABB6]">{player.nationality} · {player.age} years</p>
              </div>
              <span className="rounded-md bg-[#21C76A] px-2 py-1 font-mono text-xs font-bold text-[#00210C]">{primary}</span>
            </div>
            <div className="flex items-center justify-between border-t border-[#2C313A] px-4 py-3 text-xs">
              <span className="text-[#A7ABB6]">Current ability</span>
              <span className="font-mono font-bold text-[#21C76A]">{player.current_ability}</span>
            </div>
          </Link>
        )
      })}
    </div>
  )
}

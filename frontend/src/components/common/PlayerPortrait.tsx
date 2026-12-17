import { useState } from 'react'
import { playerPortraitUrl } from '../../services/api'

interface PlayerPortraitProps {
  playerId: number
  firstName?: string
  lastName?: string
  name?: string
  className?: string
}

function fallbackPortrait(firstName: string, lastName: string, name?: string) {
  const [givenName = '', familyName = ''] = name?.trim().split(/\s+/, 2) ?? []
  firstName ||= givenName
  lastName ||= familyName
  const initials = `${firstName[0] ?? ''}${lastName[0] ?? ''}`.toUpperCase()
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 500"><defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#172522"/><stop offset="1" stop-color="#0b1216"/></linearGradient><linearGradient id="kit" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#305f4b"/><stop offset="1" stop-color="#172c25"/></linearGradient></defs><rect width="400" height="500" fill="url(#bg)"/><circle cx="200" cy="170" r="165" fill="#dce8d2" fill-opacity=".08"/><path d="M56 500c7-99 38-164 94-194l50 26 50-26c56 30 87 95 94 194z" fill="url(#kit)"/><path d="M150 304l50 45 50-45-18-20h-64z" fill="#d4aa88"/><ellipse cx="200" cy="185" rx="74" ry="91" fill="#b9825f"/><path d="M127 177c2-66 37-104 82-104 47 0 79 41 75 102-17-12-29-34-34-52-28 25-71 38-123 36z" fill="#211915"/><path d="M128 184c-13 9-17 31-4 42l13 6m135-48c13 9 17 31 4 42l-13 6" fill="#a96e50"/><ellipse cx="173" cy="185" rx="6" ry="4" fill="#211915"/><ellipse cx="227" cy="185" rx="6" ry="4" fill="#211915"/><path d="M187 224q13 9 26 0" fill="none" stroke="#714335" stroke-width="4" stroke-linecap="round"/><path d="M175 353l25 24 25-24-25-20z" fill="#f3f0e2" fill-opacity=".92"/><text x="200" y="460" text-anchor="middle" fill="#f3f0e2" fill-opacity=".72" font-family="sans-serif" font-size="24" font-weight="700" letter-spacing="3">${initials}</text></svg>`
  return `data:image/svg+xml,${encodeURIComponent(svg)}`
}

export function PlayerPortrait({ playerId, firstName = '', lastName = '', name, className = '' }: PlayerPortraitProps) {
  const [failed, setFailed] = useState(false)
  const fallback = fallbackPortrait(firstName, lastName, name)
  const accessibleName = name ?? `${firstName} ${lastName}`.trim()

  return (
    <img
      src={failed ? fallback : playerPortraitUrl(playerId)}
      alt={`${accessibleName || 'Player'}, portrait`}
      onError={() => setFailed(true)}
      className={className}
    />
  )
}

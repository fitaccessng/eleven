import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useApi } from '../../hooks/useApi'
import { CalendarClock, Menu, Shield, WalletCards, X } from 'lucide-react'
import { ClubCrest } from '../../components/common/ClubCrest'

interface Identity { role: string }

interface Organisation {
  id: number
  name: string
  reputation: number
  level: number
  scout_credits: number
  crest_data?: string | null
  crest_style?: string
}
interface MatchHeaderData {
  next_match: {
    opponent_name: string
    kickoff_at: string
  } | null
}

const sections = [
  { label: 'Dashboard', to: '/dashboard', icon: '⌂' },
  { label: 'Scouting', to: '/scouting', icon: '◉' },
  { label: 'My Scouts', to: '/scouting/scouts', icon: '◎' },
  { label: 'Players', to: '/players', icon: '♟' },
  { label: 'My Squad', to: '/players/squad', icon: '◆' },
  { label: 'Competition', to: '/competition', icon: '▦' },
  { label: 'City League', to: '/competition/city', icon: '◷' },
  { label: 'League Table', to: '/competition/table', icon: '▥' },
  { label: 'Organisation', to: '/organisation', icon: '▣' },
  { label: 'Rewards', to: '/rewards', icon: '◇' },
  { label: 'Profile', to: '/profile', icon: '○' },
]

const pageNames: Record<string, string> = {
  '/dashboard': 'Dashboard', '/organisation': 'My Organisation', '/profile': 'Profile', '/rewards': 'Rewards',  '/scouting': 'Scouting Overview', '/scouting/scouts': 'My Scouts', '/scouting/assignments': 'Scout Assignments',
  '/scouting/discovery': 'Player Discovery', '/scouting/reports': 'Scouting Reports', '/players': 'Player Market',
  '/players/my': 'My Players', '/players/squad': 'My Squad', '/players/tactics': 'Tactics & Formation',
  '/players/development': 'Player Development', '/engine': 'Player Engine', '/competition': 'Competition', '/competition/city': 'City League', '/competition/table': 'League Table',
  '/competition/fixtures': 'Fixtures', '/competition/matches': 'Match Centre', '/competition/results': 'Season Results',
  '/finance': 'Wallet', '/finance/transactions': 'Transactions', '/finance/upgrades': 'Upgrades',
  '/finance/achievements': 'Achievements', '/finance/history': 'Career History',
}

export function AppLayout() {
  const [open, setOpen] = useState(false)
  const navigate = useNavigate()
  const { data: identity } = useApi<Identity>('/auth/me')
  const { data: organisations } = useApi<Organisation[]>('/organisations')
  const { data: matchData, error: matchError } = useApi<MatchHeaderData>('/dashboard')
  const location = useLocation()
  const visibleSections = sections

  return (
    <div className="min-h-screen bg-[#0B1018] text-white lg:flex">
      {open && <button className="fixed inset-0 z-40 bg-black/60 lg:hidden" aria-label="Close navigation" onClick={() => setOpen(false)} />}
      <aside className={`fixed inset-y-0 left-0 z-50 flex w-60 flex-col border-r border-[#2C313A] bg-[#141C27] px-3 py-4 transition-transform lg:static lg:translate-x-0 ${open ? 'translate-x-0' : '-translate-x-full'}`}>
        <div className="min-h-0 flex-1">
          <div className="flex items-center justify-between px-2 pb-5 pt-1">
            <div className="flex items-center gap-2">
              <div className="hidden h-9 w-9 items-center justify-center rounded bg-[#21C76A] text-[#00210C]"><Shield size={18} fill="currentColor" /></div>
              <div>
                <p className="font-display text-[16px] font-bold leading-4">ELEVENQUEST</p>
                <p className="text-[10px] font-bold tracking-[0.18em] text-[#21C76A]">SCOUTING SIM</p>
              </div>
            </div>
            <button className="p-2 text-[#A7ABB6] lg:hidden" onClick={() => setOpen(false)} aria-label="Close menu"><X size={18} /></button>
          </div>
          <nav className="flex min-h-0 flex-1 flex-col gap-1 overflow-y-auto px-1 pb-3" aria-label="Main navigation">
            {visibleSections.map((item) => (
              <NavLink key={item.to} to={item.to} end={item.to === '/dashboard'} onClick={() => setOpen(false)}
                className={({ isActive }) => `flex items-center gap-3 rounded px-3 py-2.5 text-[14px] font-semibold ${isActive ? 'bg-[#21C76A] text-[#00210C]' : 'text-[#A7ABB6] hover:bg-[#1C2635] hover:text-white'}`}>
                <span className="flex w-5 justify-center text-[15px]">{item.icon}</span>
                {item.label}
              </NavLink>
            ))}
          </nav>
        </div>
        <div className="mt-auto flex items-center gap-2 rounded-xl border border-[#2C313A] bg-[#1C2635] p-2">
          <ClubCrest style={organisations?.[0]?.crest_style ?? 'shield-green'} image={organisations?.[0]?.crest_data} className="h-10 w-9" />
          <div className="min-w-0">
            <p className="truncate text-[13px] font-semibold">{organisations?.[0]?.name ?? 'No organisation'}</p>
            <p className="truncate text-[11px] text-[#A7ABB6]">
              {organisations?.[0] ? `Level ${organisations[0].level} · Reputation ${organisations[0].reputation}` : 'Create or join an organisation'}
            </p>
          </div>
        </div>
        <button
          onClick={async () => {
            try {
              await fetch('/api/auth/logout-all', {
                method: 'POST',
                headers: { Authorization: `Bearer ${localStorage.getItem('elevenquest_token') ?? ''}` },
              })
            } finally {
              localStorage.removeItem('elevenquest_token')
              navigate('/')
            }
          }}
          className="mt-3 w-full shrink-0 rounded-lg border border-[#2C313A] px-3 py-2 text-sm font-bold text-[#A7ABB6] hover:border-red-400 hover:text-red-300"
        >
          Logout
        </button>
      </aside>

      <div className="min-w-0 flex-1">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-[#2C313A] bg-[#141C27] px-4 lg:px-6">
          <div className="flex items-center gap-3">
            <button className="rounded p-2 text-[#A7ABB6] hover:bg-[#1C2635] lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu"><Menu size={20} /></button>
            <h1 className="font-display text-[24px] font-bold">{pageNames[location.pathname] ?? 'ELEVENQUEST'}</h1>
          </div>
          <div className="flex items-center gap-2">
            <div className="mt-auto flex items-center gap-2 rounded-xl border border-[#2C313A] bg-[#1C2635] px-2 py-1.5 sm:px-3 sm:py-2">
              <WalletCards size={16} className="shrink-0 text-[#F4C542]" />
              <div>
                <p className="hidden text-[9px] font-bold uppercase tracking-wider text-[#A7ABB6] sm:block">Club bank</p>
                <p className="whitespace-nowrap font-mono text-[11px] font-bold text-[#F4C542] sm:text-[12px]">
                  {organisations?.[0]?.scout_credits?.toLocaleString() ?? '0'} SC
                </p>
              </div>
            </div>
            <div className="flex min-w-0 items-center gap-2 rounded border border-[#2C313A] bg-[#1C2635] px-2 py-1.5 sm:px-3 sm:py-2" title={matchData?.next_match ? `vs ${matchData.next_match.opponent_name}` : undefined}>
              <CalendarClock size={16} className="shrink-0 text-[#21C76A]" />
              <div className="min-w-0">
                <p className="hidden text-[9px] font-bold uppercase tracking-wider text-[#A7ABB6] sm:block">
                  {matchData?.next_match ? `vs ${matchData.next_match.opponent_name}` : 'Next match'}
                </p>
                <MatchCountdown
                  kickoffAt={matchData?.next_match?.kickoff_at ?? null}
                  unavailable={Boolean(matchError)}
                />
              </div>
            </div>
            <button aria-label="Club profile" className="hidden h-9 w-9 shrink-0 items-center justify-center rounded-full border border-[#2C313A] bg-[#243144] text-sm font-bold">
              {organisations?.[0]?.name?.slice(0, 2).toUpperCase() ?? '0'}
            </button>
          </div>
        </header>
        <main className="p-4 sm:p-6 lg:p-8"><Outlet /></main>
      </div>
    </div>
  )
}

function MatchCountdown({ kickoffAt, unavailable }: { kickoffAt: string | null; unavailable: boolean }) {
  const [now, setNow] = useState(() => Date.now())

  useEffect(() => {
    if (!kickoffAt) return
    const timer = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(timer)
  }, [kickoffAt])

  if (unavailable) {
    return <p className="whitespace-nowrap text-[10px] text-red-300 sm:text-xs">Match data unavailable</p>
  }
  if (!kickoffAt) {
    return <p className="whitespace-nowrap text-[10px] text-[#A7ABB6] sm:text-xs">No match scheduled</p>
  }

  const remaining = Date.parse(kickoffAt) - now
  if (!Number.isFinite(remaining)) {
    return <p className="whitespace-nowrap text-[10px] text-red-300 sm:text-xs">Invalid kickoff time</p>
  }
  if (remaining <= 0) {
    return <p className="whitespace-nowrap font-mono text-[10px] font-bold text-[#F4C542] sm:text-xs">Kickoff due</p>
  }

  const seconds = Math.floor(remaining / 1000)
  const days = Math.floor(seconds / 86400)
  const hours = Math.floor((seconds % 86400) / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  const remainder = seconds % 60
  const countdown = `${days > 0 ? `${days}d ` : ''}${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}:${String(remainder).padStart(2, '0')}`

  return <time dateTime={kickoffAt} className="whitespace-nowrap font-mono text-[10px] font-bold text-white sm:text-xs">{countdown}</time>
}

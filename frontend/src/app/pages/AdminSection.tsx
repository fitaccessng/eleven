import { Link, useLocation } from 'react-router-dom'

const pageCopy: Record<string, { title: string; detail: string; cards: string[] }> = {
  users: { title: 'User Management', detail: 'Accounts, profiles, roles, ownership and account history.', cards: ['All users', 'Account status', 'Suspensions', 'Admin roles'] },
  organisations: { title: 'Organisation Management', detail: 'Owners, squads, reputation, levels and club facilities.', cards: ['Organisation list', 'Owners', 'Squads', 'Reputation'] },
  players: { title: 'Player Management', detail: 'Player database, attributes, potential, development and career history.', cards: ['Player database', 'Attributes', 'True potential', 'Career history'] },
  scouting: { title: 'Scouting Management', detail: 'Scout windows, watchlists, recruitment and scouting activity.', cards: ['Scouting windows', 'Watchlists', 'Scout activity', 'Reports'] },
  seasons: { title: 'League & Season Management', detail: 'Cities, fixtures, tables, promotions and relegations.', cards: ['City leagues', 'Season schedule', 'Fixtures', 'League tables'] },
  economy: { title: 'Economy Management', detail: 'USD economy, Scout Credits, prices, rewards and exchange rates.', cards: ['Scout Credits', 'Player prices', 'Rewards', 'USD / FX'] },
  engine: { title: 'Game Engine', detail: 'Match, player development and scouting engine monitoring.', cards: ['Match engine', 'Development engine', 'Scouting engine', 'Background jobs'] },
  images: { title: 'Image Generation', detail: 'Portrait review, generation and controlled Pollinations batches.', cards: ['Portrait status', 'Generate missing', 'Review portraits', 'Regenerate player'] },
  monitoring: { title: 'System Monitoring', detail: 'Health checks, errors, services and background activity.', cards: ['API health', 'Database', 'Job status', 'Error feed'] },
  audit: { title: 'Audit Logs', detail: 'Immutable records of sensitive administrative changes.', cards: ['Recent changes', 'Admin actions', 'Economy changes', 'Security events'] },
  settings: { title: 'Settings & Security', detail: 'Admin accounts, permissions, configuration and notifications.', cards: ['Admin accounts', 'Permissions', 'Game settings', 'Notifications'] },
}

export function AdminSection() {
  const location = useLocation()
  const key = location.pathname.split('/').filter(Boolean).at(-1) ?? 'overview'
  const copy = pageCopy[key] ?? { title: 'Administration', detail: 'ELEVENQUEST administration tools.', cards: ['Overview', 'Controls', 'Records', 'Reports'] }
  return (
    <section className="space-y-6">
      <header><p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#B7DD7A]">Administration</p><h1 className="mt-1 font-display text-3xl font-black text-white">{copy.title}</h1><p className="mt-1 text-sm text-slate-500">{copy.detail}</p></header>
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {copy.cards.map((card) => <article key={card} className="rounded-2xl border border-white/[0.07] bg-[#0d1318] p-5"><p className="text-[9px] font-bold uppercase tracking-wider text-slate-600">Control area</p><h2 className="mt-2 text-sm font-black text-slate-200">{card}</h2><p className="mt-2 text-xs leading-5 text-slate-500">Live data and administrative actions will be available here.</p><Link to="/admin" className="mt-4 inline-flex text-[10px] font-bold text-[#B7DD7A]">Back to overview →</Link></article>)}
      </div>
    </section>
  )
}

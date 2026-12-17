import { useEffect, useState } from 'react'
import { Navigate, Outlet, Route, Routes } from 'react-router-dom'
import { AppLayout } from './app/layouts/AppLayout'
import { Dashboard } from './app/pages/Dashboard'
import { MyOrganisation } from './app/pages/MyOrganisation'
import { Profile } from './app/pages/Profile'
import { Rewards } from './app/pages/Rewards'
import { ScoutingOverview } from './app/pages/ScoutingOverview'
import { MyScouts } from './app/pages/MyScouts'
import { ScoutAssignments } from './app/pages/ScoutAssignments'
import { PlayerDiscovery } from './app/pages/PlayerDiscovery'
import { ScoutingReports } from './app/pages/ScoutingReports'
import { PlayerMarket } from './app/pages/PlayerMarket'
import { MyPlayers } from './app/pages/MyPlayers'
import { MySquad } from './app/pages/MySquad'
import { TacticsFormation } from './app/pages/TacticsFormation'
import { PlayerDevelopment } from './app/pages/PlayerDevelopment'
import { CityLeague } from './app/pages/CityLeague'
import { LeagueTable } from './app/pages/LeagueTable'
import { Fixtures } from './app/pages/Fixtures'
import { MatchCentre } from './app/pages/MatchCentre'
import { SeasonResults } from './app/pages/SeasonResults'
import { Wallet } from './app/pages/Wallet'
import { Transactions } from './app/pages/Transactions'
import { Upgrades } from './app/pages/Upgrades'
import { Achievements } from './app/pages/Achievements'
import { CareerHistory } from './app/pages/CareerHistory'
import { Landing } from './app/pages/Landing'
import { PlayerDetail } from './app/pages/PlayerDetail'
import { PlayerEngine } from './app/pages/PlayerEngine'
import { AdminLayout } from './app/layouts/AdminLayout'
import { AdminOverview } from './app/pages/AdminOverview'
import { AdminUsers, AdminOrganisations, AdminPlayers, AdminEconomy } from './app/pages/AdminSections'
import { AdminSection } from './app/pages/AdminSection'
import { AdminScoutingLive, AdminSeasonsLive, AdminEngineLive, AdminImagesLive } from './app/pages/AdminLiveSections'
import { api } from './services/api'
import { AdminLogin } from './app/pages/AdminLogin'
import { AdminBootstrap } from './app/pages/AdminBootstrap'
import { MessageProvider } from './components/common/MessageModal'

function AdminRoutes() {
  const token = localStorage.getItem('elevenquest_token')
  if (!token) return <Navigate to="/admin/login" replace />
  const [allowed, setAllowed] = useState<boolean | null>(null)
  useEffect(() => {
    let active = true
    api.get<{ role: string }>('/auth/me')
      .then((identity) => active && setAllowed(['admin', 'super_admin', 'game_admin', 'finance_admin', 'support_admin', 'technical_admin'].includes(identity.role)))
      .catch(() => active && setAllowed(false))
    return () => { active = false }
  }, [])
  if (allowed === null) return <div className="grid min-h-screen place-items-center bg-[#090d12] text-sm text-slate-400">Checking administrator access…</div>
  if (!allowed) return <Navigate to="/dashboard" replace />
  return <Outlet />
}

function AuthenticatedRoutes() {
  const token = localStorage.getItem('elevenquest_token')
  return token ? <Outlet /> : <Navigate to="/" replace />
}

export default function App() {
  return (
    <MessageProvider>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/admin/login" element={<AdminLogin />} />
        <Route path="/admin/bootstrap" element={<AdminBootstrap />} />
        <Route element={<AuthenticatedRoutes />}>
          <Route element={<AppLayout />}>
            <Route path="dashboard" element={<Dashboard />} />
            <Route path="organisation" element={<MyOrganisation />} />
            <Route path="profile" element={<Profile />} />
            <Route path="rewards" element={<Rewards />} />
            <Route path="scouting" element={<ScoutingOverview />} />
            <Route path="scouting/scouts" element={<MyScouts />} />
            <Route path="scouting/assignments" element={<ScoutAssignments />} />
            <Route path="scouting/discovery" element={<PlayerDiscovery />} />
            <Route path="scouting/reports" element={<ScoutingReports />} />
            <Route path="players" element={<PlayerMarket />} />
            <Route path="players/:playerId" element={<PlayerDetail />} />
            <Route path="players/:playerId/engine" element={<PlayerEngine />} />
            <Route path="players/my" element={<MyPlayers />} />
            <Route path="players/squad" element={<MySquad />} />
            <Route path="players/tactics" element={<TacticsFormation />} />
            <Route path="players/development" element={<PlayerDevelopment />} />
            <Route path="competition" element={<MatchCentre />} />
            <Route path="competition/city" element={<CityLeague />} />
            <Route path="competition/table" element={<LeagueTable />} />
            <Route path="competition/fixtures" element={<Fixtures />} />
            <Route path="competition/matches" element={<MatchCentre />} />
            <Route path="competition/results" element={<SeasonResults />} />
            <Route path="finance" element={<Wallet />} />
            <Route path="finance/transactions" element={<Transactions />} />
            <Route path="finance/upgrades" element={<Upgrades />} />
            <Route path="finance/achievements" element={<Achievements />} />
            <Route path="finance/history" element={<CareerHistory />} />
          </Route>
        </Route>
        <Route element={<AdminRoutes />}>
          <Route element={<AdminLayout />}>
            <Route path="/admin" element={<AdminOverview />} />
            <Route path="/admin/users" element={<AdminUsers />} />
            <Route path="/admin/organisations" element={<AdminOrganisations />} />
            <Route path="/admin/players" element={<AdminPlayers />} />
            <Route path="/admin/scouting" element={<AdminScoutingLive />} />
            <Route path="/admin/seasons" element={<AdminSeasonsLive />} />
            <Route path="/admin/economy" element={<AdminEconomy />} />
            <Route path="/admin/engine" element={<AdminEngineLive />} />
            <Route path="/admin/images" element={<AdminImagesLive />} />
            <Route path="/admin/monitoring" element={<AdminSection />} />
            <Route path="/admin/audit" element={<AdminSection />} />
            <Route path="/admin/settings" element={<AdminSection />} />
          </Route>
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </MessageProvider>
  )
}

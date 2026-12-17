import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { MessageNotice } from '../../components/common/MessageModal'
import { ArrowDownLeft, ArrowUpRight, Building2, CircleDollarSign, Clock3, HandCoins, History, Shield, Users } from 'lucide-react'
import { Link } from 'react-router-dom'
import { StateMessage } from '../../components/common/StateMessage'
import { ClubCrest } from '../../components/common/ClubCrest'
import { useCurrency } from '../../hooks/useCurrency'
import { formatUsdAmount } from '../../services/currency'
import { useApi } from '../../hooks/useApi'
import { api } from '../../services/api'

interface Organisation {
  id: number
  name: string
  city: string | null
  country: string | null
  level: number
  reputation: number
  scout_credits: number
  cash_balance_usd: number
  crest_style: string
  crest_data: string | null
}

interface ClubPlayer {
  id: number
  first_name: string
  last_name: string
  age: number
  nationality: string
  current_ability: number
  contract_years: number
  market_value_eur: number
  loaned_to_organisation_id: number | null
  loan_ends_at: string | null
  is_owned: boolean
}

interface Transaction {
  id: number
  amount_usd: number
  category: string
  description: string
  created_at: string
}

interface OrganisationData {
  organisation: Organisation
  roster_count: number
  owned_roster_count: number
  players: ClubPlayer[]
  recent_transactions: Transaction[]
}

interface Deal {
  id: number
  player_id: number
  player_name: string
  deal_type: 'transfer' | 'loan'
  amount_usd: number
  loan_months: number | null
  status: 'pending' | 'accepted' | 'rejected'
  is_incoming: boolean
  loan_ends_at: string | null
}



export function MyOrganisation() {
  const { currency } = useCurrency()
  const { data, loading, error } = useApi<OrganisationData>('/organisations/mine')
  const [overview, setOverview] = useState<OrganisationData | null>(null)
  const [deals, setDeals] = useState<Deal[] | null>(null)
  const [dealError, setDealError] = useState('')
  const [busyDeal, setBusyDeal] = useState<number | null>(null)

  useEffect(() => setOverview(data), [data])

  const loadDeals = useCallback(async () => {
    try {
      setDeals(await api.get<Deal[]>('/organisations/mine/deals'))
      setDealError('')
    } catch (reason) {
      setDealError(reason instanceof Error ? reason.message : 'Unable to load player offers.')
    }
  }, [])

  useEffect(() => { void loadDeals() }, [loadDeals])

  async function respond(dealId: number, accepted: boolean) {
    setBusyDeal(dealId)
    setDealError('')
    try {
      await api.post(`/organisations/mine/deals/${dealId}/decision`, { accepted })
      await loadDeals()
      setOverview(await api.get<OrganisationData>('/organisations/mine'))
    } catch (reason) {
      setDealError(reason instanceof Error ? reason.message : 'Unable to respond to the offer.')
    } finally {
      setBusyDeal(null)
    }
  }

  return (
    <section className="mx-auto max-w-7xl space-y-6">
      {loading && <StateMessage title="Loading your organisation" />}
      {error && <StateMessage tone="error" title="Organisation unavailable" detail={error} />}
      {!loading && !error && !data && <StateMessage title="No organisation is linked to your account" detail="Register or join an organisation to manage club operations." />}
      {overview && (
        <>
          <header className="relative overflow-hidden rounded-2xl border border-[#34423C] bg-[radial-gradient(ellipse_at_85%_0%,rgba(183,221,122,.14),transparent_38%),linear-gradient(125deg,#17211f,#111918_62%,#12231b)] p-6 sm:p-8">
            <div className="relative flex flex-wrap items-center gap-5">
              <ClubCrest style={overview.organisation.crest_style} image={overview.organisation.crest_data} className="h-20 w-16" />
              <div className="min-w-0 flex-1">
                <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#B7DD7A]">Club operations</p>
                <h1 className="mt-1 truncate font-display text-4xl font-bold text-[#F0EEE7]">{overview.organisation.name}</h1>
                <p className="mt-2 text-sm text-[#A7B2A9]">{[overview.organisation.city, overview.organisation.country].filter(Boolean).join(', ') || 'Location not set'} · Level {overview.organisation.level} · Reputation {overview.organisation.reputation}</p>
              </div>
              <Link to="/profile" className="rounded-lg border border-white/15 px-4 py-2.5 text-xs font-bold text-[#E4E8DE] hover:bg-white/5">Account profile</Link>
            </div>
          </header>

          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <Metric icon={<CircleDollarSign size={17} />} label="Available club funds" value={formatUsdAmount(overview.organisation.cash_balance_usd, currency)} accent />
            <Metric icon={<Users size={17} />} label="First-team squad" value={`${overview.roster_count} players`} />
            <Metric icon={<Shield size={17} />} label="Club reputation" value={String(overview.organisation.reputation)} />
            <Metric icon={<Building2 size={17} />} label="Scout credits" value={overview.organisation.scout_credits.toLocaleString()} />
          </div>

          <div className="grid gap-5 xl:grid-cols-[1.1fr_0.9fr]">
            <section className="rounded-2xl border border-[#34423C] bg-[#121B19] p-5">
              <div className="flex flex-wrap items-end justify-between gap-3">
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#91A098]">Squad assets</p>
                  <h2 className="mt-1 font-display text-xl font-bold text-[#F0EEE7]">Players & contracts</h2>
                </div>
                <Link to="/players/squad" className="text-xs font-bold text-[#B7DD7A] hover:text-white">Manage squad →</Link>
              </div>
              {overview.players.length === 0 ? (
                <p className="mt-4 rounded-lg border border-dashed border-white/10 p-4 text-sm text-[#91A098]">Your organisation has no contracted players yet.</p>
              ) : (
                <div className="mt-4 overflow-x-auto">
                  <table className="w-full min-w-[560px] text-left">
                    <thead className="text-[9px] font-bold uppercase tracking-[0.13em] text-[#748078]"><tr><th className="pb-2">Player</th><th className="pb-2">Age</th><th className="pb-2">Contract</th><th className="pb-2 text-right">Market value</th><th className="pb-2">Status</th></tr></thead>
                    <tbody>
                      {overview.players.map((player) => (
                        <tr key={player.id} className="border-t border-white/[0.05] text-xs">
                          <td className="py-3 font-semibold text-[#E4E8DE]"><Link to={`/players/${player.id}`} className="hover:text-[#B7DD7A]">{player.first_name} {player.last_name}</Link><span className="ml-2 font-mono text-[9px] text-[#748078]">EQ-{String(player.id).padStart(4, '0')}</span></td>
                          <td className="py-3 text-[#A7B2A9]">{player.age}</td>
                          <td className="py-3 text-[#A7B2A9]">{player.contract_years}y</td>
                          <td className="py-3 text-right font-mono text-[#C8D1C8]">{player.market_value_eur ? formatUsdAmount(player.market_value_eur, currency) : '—'}</td>
                          <td className="py-3">{!player.is_owned ? <span className="rounded bg-[#80B4D8]/10 px-2 py-1 text-[9px] font-bold text-[#9DCBE8]">Loaned in</span> : player.loaned_to_organisation_id ? <span className="rounded bg-[#D19A61]/10 px-2 py-1 text-[9px] font-bold text-[#D9B986]">Loaned out</span> : <span className="rounded bg-[#B7DD7A]/10 px-2 py-1 text-[9px] font-bold text-[#B7DD7A]">Contracted</span>}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              <div className="mt-4 flex flex-wrap gap-2 border-t border-white/[0.06] pt-4">
                <Link to="/players" className="inline-flex items-center gap-1.5 rounded-lg bg-[#B7DD7A] px-3 py-2 text-[10px] font-bold text-[#172019]"><Users size={13} />Find players</Link>
                <button type="button" onClick={() => void loadDeals()} className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 px-3 py-2 text-[10px] font-bold text-[#C8D1C8] hover:bg-white/5"><HandCoins size={13} />Offers & loans</button>
                <Link to="/finance/transactions" className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 px-3 py-2 text-[10px] font-bold text-[#C8D1C8] hover:bg-white/5"><History size={13} />Finance history</Link>
              </div>
            </section>

            <div className="space-y-5">
              <section className="rounded-2xl border border-[#34423C] bg-[#121B19] p-5">
                <div className="flex items-center gap-2"><History size={16} className="text-[#B7DD7A]" /><h2 className="font-display text-lg font-bold text-[#F0EEE7]">Recent club transactions</h2></div>
                {overview.recent_transactions.length === 0 ? (
                  <p className="mt-4 text-xs leading-5 text-[#91A098]">No cash transfers have been recorded yet. Accepted transfer or loan agreements will appear here.</p>
                ) : (
                  <ul className="mt-3 space-y-2">
                    {overview.recent_transactions.map((transaction) => (
                      <li key={transaction.id} className="flex items-start gap-2.5 rounded-lg bg-[#0E1715] p-3">
                        {transaction.amount_usd >= 0 ? <ArrowDownLeft size={15} className="mt-0.5 text-[#B7DD7A]" /> : <ArrowUpRight size={15} className="mt-0.5 text-[#D9B986]" />}
                        <span className="min-w-0 flex-1"><span className="block text-xs font-semibold text-[#C8D1C8]">{transaction.description}</span><span className="mt-1 flex items-center gap-1 text-[9px] text-[#748078]"><Clock3 size={10} />{new Date(transaction.created_at).toLocaleString()}</span></span>
                        <b className={`shrink-0 font-mono text-xs ${transaction.amount_usd >= 0 ? 'text-[#B7DD7A]' : 'text-[#D9B986]'}`}>{transaction.amount_usd >= 0 ? '+' : '−'}{formatUsdAmount(Math.abs(transaction.amount_usd), currency)}</b>
                      </li>
                    ))}
                  </ul>
                )}
              </section>

              {deals && (
                <section className="rounded-2xl border border-[#34423C] bg-[#121B19] p-5">
                  <h2 className="font-display text-lg font-bold text-[#F0EEE7]">Transfer & loan offers</h2>
                  {deals.length === 0 ? <p className="mt-3 text-xs text-[#91A098]">No offers received or sent yet. Open a rival club in City League to negotiate.</p> : (
                    <ul className="mt-3 space-y-2">
                      {deals.map((deal) => (
                        <li key={deal.id} className="rounded-lg border border-white/[0.06] bg-[#0E1715] p-3">
                          <div className="flex items-start justify-between gap-2">
                            <div><p className="text-xs font-bold text-[#E4E8DE]">{deal.player_name}</p><p className="mt-1 text-[10px] text-[#91A098]">{deal.is_incoming ? 'Received' : 'Sent'} {deal.deal_type} · {formatUsdAmount(deal.amount_usd, currency)}{deal.loan_months ? ` · ${deal.loan_months} months` : ''}</p></div>
                            <span className="rounded-full border border-white/10 px-2 py-1 text-[9px] font-bold uppercase text-[#A7B2A9]">{deal.status}</span>
                          </div>
                          {deal.is_incoming && deal.status === 'pending' && (
                            <div className="mt-2 flex gap-2">
                              <button type="button" disabled={busyDeal === deal.id} onClick={() => void respond(deal.id, true)} className="rounded bg-[#B7DD7A] px-2.5 py-1.5 text-[9px] font-bold text-[#172019] disabled:opacity-50">{busyDeal === deal.id ? 'Saving…' : 'Accept'}</button>
                              <button type="button" disabled={busyDeal === deal.id} onClick={() => void respond(deal.id, false)} className="rounded border border-white/10 px-2.5 py-1.5 text-[9px] font-bold text-[#C8D1C8] disabled:opacity-50">Reject</button>
                            </div>
                          )}
                        </li>
                      ))}
                    </ul>
                  )}
                  {dealError && <MessageNotice message={dealError} tone="error" />}
                </section>
              )}
            </div>
          </div>
        </>
      )}
    </section>
  )
}

function Metric({ icon, label, value, accent = false }: { icon: ReactNode; label: string; value: string; accent?: boolean }) {
  return (
    <article className="rounded-xl border border-[#34423C] bg-[#121B19] p-4">
      <div className={`flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.13em] ${accent ? 'text-[#B7DD7A]' : 'text-[#91A098]'}`}>{icon}{label}</div>
      <p className={`mt-3 font-mono text-xl font-bold ${accent ? 'text-[#B7DD7A]' : 'text-[#E4E8DE]'}`}>{value}</p>
    </article>
  )
}

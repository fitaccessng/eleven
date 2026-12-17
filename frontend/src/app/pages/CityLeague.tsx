import { FormEvent, useState } from 'react'
import { MessageNotice } from '../../components/common/MessageModal'
import { PlayerPortrait } from '../../components/common/PlayerPortrait'
import { ArrowRight, HandCoins, MapPin, Shield, Users, X } from 'lucide-react'
import { Link } from 'react-router-dom'
import { StateMessage } from '../../components/common/StateMessage'
import { ClubCrest } from '../../components/common/ClubCrest'
import { useApi } from '../../hooks/useApi'
import { useCurrency } from '../../hooks/useCurrency'
import { formatUsdAmount } from '../../services/currency'
import { api } from '../../services/api'

interface LeaguePlayer {
  id: number
  first_name: string
  last_name: string
  age: number
  nationality: string
  current_ability: number
  positions: { position: string; is_primary: boolean }[]
}

interface LeagueClub {
  id: number
  name: string
  city: string | null
  country: string | null
  level: number
  reputation: number
  crest_style: string
  crest_data: string | null
  player_count: number
  position: number
  is_current_club: boolean
  players: LeaguePlayer[]
}

interface CityLeagueData {
  league_name: string | null
  city: string | null
  country: string | null
  current_club_id: number | null
  clubs: LeagueClub[]
}

export function CityLeague() {
  const { currency } = useCurrency()
  const { data, loading, error } = useApi<CityLeagueData>('/leagues/city')
  const [selectedClubId, setSelectedClubId] = useState<number | null>(null)
  const [offerPlayer, setOfferPlayer] = useState<LeaguePlayer | null>(null)
  const [dealType, setDealType] = useState<'transfer' | 'loan'>('transfer')
  const [amount, setAmount] = useState('')
  const [loanMonths, setLoanMonths] = useState('6')
  const [offerError, setOfferError] = useState('')
  const [offerNotice, setOfferNotice] = useState('')
  const [sendingOffer, setSendingOffer] = useState(false)
  const selectedClub = data?.clubs.find((club) => club.id === selectedClubId) ?? null

  async function submitOffer(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!offerPlayer) return
    setSendingOffer(true)
    setOfferError('')
    setOfferNotice('')
    try {
      await api.post('/organisations/mine/deals', {
        player_id: offerPlayer.id,
        deal_type: dealType,
        amount_usd: Number(amount),
        ...(dealType === 'loan' ? { loan_months: Number(loanMonths) } : {}),
      })
      setOfferNotice(`Your ${dealType} offer for ${offerPlayer.first_name} ${offerPlayer.last_name} was sent to their club for approval.`)
      setOfferPlayer(null)
      setAmount('')
    } catch (reason) {
      setOfferError(reason instanceof Error ? reason.message : 'Unable to send this player offer.')
    } finally {
      setSendingOffer(false)
    }
  }

  return (
    <section className="mx-auto max-w-7xl space-y-6">
      <header className="rounded-2xl border border-[#34423C] bg-[radial-gradient(ellipse_at_85%_0%,rgba(183,221,122,.14),transparent_38%),linear-gradient(125deg,#17211f,#111918_62%,#12231b)] p-6 sm:p-8">
        <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#B7DD7A]">Local competition</p>
        <h1 className="mt-2 font-display text-4xl font-bold text-[#F0EEE7]">{data?.league_name ?? 'City League'}</h1>
        <p className="mt-2 flex items-center gap-1.5 text-sm text-[#A7B2A9]">
          <MapPin size={14} /> {[data?.city, data?.country].filter(Boolean).join(', ') || 'Set your club location to join a city league'}
        </p>
      </header>

      {loading && <StateMessage title="Loading city league" />}
      {error && <StateMessage tone="error" title="City league unavailable" detail={error} />}
      {!loading && !error && data && data.clubs.length === 0 && (
        <div className="rounded-2xl border border-dashed border-[#34423C] bg-[#121B19] p-8 text-center">
          <p className="font-display text-xl font-bold text-[#E4E8DE]">No city league yet</p>
          <p className="mt-2 text-sm text-[#91A098]">{data.city && data.country ? 'Your organisation is not enrolled in an active city league yet. Ask an administrator to include it in a league.' : 'Add a city and country to your organisation profile before an administrator can enrol it in a league.'}</p>
        </div>
      )}
      {!loading && !error && data && data.clubs.length > 0 && (
        <div className="grid gap-5 xl:grid-cols-[0.8fr_1.2fr]">
          <section className="rounded-2xl border border-[#34423C] bg-[#121B19] p-4 sm:p-5">
            <div className="mb-4 flex items-center justify-between gap-3">
              <div>
                <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#91A098]">Neighbourhood clubs</p>
                <h2 className="mt-1 font-display text-xl font-bold text-[#F0EEE7]">{data.clubs.length} organisations</h2>
              </div>
              <Link to="/competition/table" className="inline-flex items-center gap-1 text-xs font-bold text-[#B7DD7A] hover:text-white">League table <ArrowRight size={13} /></Link>
            </div>
            <div className="space-y-2">
              {data.clubs.map((club) => (
                <button
                  type="button"
                  key={club.id}
                  onClick={() => setSelectedClubId(club.id)}
                  className={`flex w-full items-center gap-3 rounded-xl border p-3 text-left transition ${selectedClub?.id === club.id ? 'border-[#B7DD7A]/50 bg-[#B7DD7A]/[0.07]' : 'border-white/[0.07] bg-[#0E1715] hover:border-white/20'}`}
                >
                  <span className="w-7 text-center font-mono text-xs font-bold text-[#91A098]">#{club.position}</span>
                  <ClubCrest style={club.crest_style} image={club.crest_data} className="h-10 w-9" />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-sm font-bold text-[#E4E8DE]">{club.name}</span>
                    <span className="mt-1 flex items-center gap-2 text-[10px] text-[#91A098]"><Users size={11} />{club.player_count} players <span>·</span> Level {club.level}</span>
                  </span>
                  {club.is_current_club && <span className="rounded bg-[#B7DD7A]/10 px-2 py-1 text-[9px] font-bold uppercase text-[#B7DD7A]">You</span>}
                </button>
              ))}
            </div>
          </section>

          <section className="min-w-0 rounded-2xl border border-[#34423C] bg-[#121B19] p-4 sm:p-5">
            {selectedClub ? (
              <>
                <div className="flex items-start gap-4 border-b border-white/[0.07] pb-5">
                  <ClubCrest style={selectedClub.crest_style} image={selectedClub.crest_data} className="h-16 w-14" />
                  <div className="min-w-0 flex-1">
                    <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#B7DD7A]">{selectedClub.is_current_club ? 'Your organisation' : 'Rival organisation'} · #{selectedClub.position}</p>
                    <h2 className="mt-1 font-display text-2xl font-bold text-[#F0EEE7]">{selectedClub.name}</h2>
                    <p className="mt-1 text-xs text-[#91A098]">{selectedClub.city}, {selectedClub.country} · Level {selectedClub.level} · Reputation {selectedClub.reputation}</p>
                  </div>
                </div>
                <div className="mt-5 flex items-center justify-between gap-3">
                  <h3 className="font-display text-lg font-bold text-[#E4E8DE]">Public squad</h3>
                  <span className="text-xs text-[#91A098]">{selectedClub.player_count} players</span>
                </div>
                {selectedClub.players.length === 0 ? (
                  <p className="mt-4 rounded-lg border border-dashed border-white/10 p-4 text-sm text-[#91A098]">This club has no players assigned.</p>
                ) : (
                  <div className="mt-3 grid gap-2 sm:grid-cols-2">
                    {selectedClub.players.map((player) => {
                      const position = player.positions.find((entry) => entry.is_primary)?.position ?? '—'
                      return (
                        <article key={player.id} className="flex min-w-0 items-center gap-3 rounded-lg border border-white/[0.07] bg-[#0E1715] p-2.5">
                          <Link to={`/players/${player.id}`} className="shrink-0">
                            <PlayerPortrait playerId={player.id} firstName={player.first_name} lastName={player.last_name} className="h-12 w-12 rounded-lg bg-[#1B2925] object-cover" />
                          </Link>
                          <Link to={`/players/${player.id}`} className="min-w-0 flex-1">
                            <span className="block truncate text-xs font-bold text-[#E4E8DE]">{player.first_name} {player.last_name}</span>
                            <span className="mt-1 block truncate text-[10px] text-[#91A098]">{position} · {player.nationality} · {player.age}y</span>
                          </Link>
                          <span className="flex items-center gap-1 text-xs font-mono font-bold text-[#B7DD7A]"><Shield size={12} />{player.current_ability}</span>
                          {!selectedClub.is_current_club && (
                            <button type="button" onClick={() => { setOfferPlayer(player); setOfferError(''); setOfferNotice('') }} aria-label={`Make an offer for ${player.first_name} ${player.last_name}`} className="rounded-md bg-[#B7DD7A]/10 p-2 text-[#B7DD7A] hover:bg-[#B7DD7A]/20"><HandCoins size={15} /></button>
                          )}
                        </article>
                      )
                    })}
                  </div>
                )}
              </>
            ) : (
              <div className="flex min-h-64 flex-col items-center justify-center text-center">
                <Shield size={24} className="text-[#B7DD7A]" />
                <p className="mt-3 font-display text-lg font-bold text-[#E4E8DE]">Select a club</p>
                <p className="mt-1 max-w-xs text-xs leading-5 text-[#91A098]">Review club details and publicly visible players in your local league.</p>
              </div>
            )}
          </section>
        </div>
      )}
      {offerNotice && <MessageNotice message={`${offerNotice} View and respond to proposals on My Organisation.`} tone="success" />}
      {offerPlayer && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setOfferPlayer(null) }}>
          <section role="dialog" aria-modal="true" aria-labelledby="player-offer-title" className="w-full max-w-md rounded-2xl border border-[#34423C] bg-[#121B19] p-5 shadow-2xl">
            <div className="flex items-start justify-between gap-4">
              <div><p className="text-[10px] font-bold uppercase tracking-[0.17em] text-[#B7DD7A]">Club negotiation</p><h2 id="player-offer-title" className="mt-1 font-display text-xl font-bold text-[#F0EEE7]">Offer for {offerPlayer.first_name} {offerPlayer.last_name}</h2></div>
              <button type="button" onClick={() => setOfferPlayer(null)} aria-label="Close offer form" className="rounded p-1.5 text-[#91A098] hover:bg-white/5"><X size={17} /></button>
            </div>
            <p className="mt-2 text-xs leading-5 text-[#91A098]">The current club must accept before a transfer completes or a loan begins. Accepted fees are paid from club cash in USD.</p>
            <form onSubmit={(event) => void submitOffer(event)} className="mt-4 space-y-3">
              <label className="block text-xs font-semibold text-[#C8D1C8]">Deal type
                <select value={dealType} onChange={(event) => setDealType(event.target.value as 'transfer' | 'loan')} className="mt-1.5 w-full rounded-lg border border-[#34423C] bg-[#0A1211] px-3 py-2.5 text-sm text-white">
                  <option value="transfer">Permanent transfer</option><option value="loan">Loan</option>
                </select>
              </label>
              <label className="block text-xs font-semibold text-[#C8D1C8]">Offer fee (€)
                <input required type="number" min="0" max="2000000000" step="1000" value={amount} onChange={(event) => setAmount(event.target.value)} className="mt-1.5 w-full rounded-lg border border-[#34423C] bg-[#0A1211] px-3 py-2.5 text-sm text-white" placeholder="Enter your offer amount" />
              </label>
              {dealType === 'loan' && (
                <label className="block text-xs font-semibold text-[#C8D1C8]">Loan duration (months)
                  <input required type="number" min="1" max="36" value={loanMonths} onChange={(event) => setLoanMonths(event.target.value)} className="mt-1.5 w-full rounded-lg border border-[#34423C] bg-[#0A1211] px-3 py-2.5 text-sm text-white" />
                </label>
              )}
              {offerError && <MessageNotice message={offerError} tone="error" />}
              <button type="submit" disabled={sendingOffer || amount === ''} className="w-full rounded-lg bg-[#B7DD7A] px-4 py-2.5 text-xs font-bold text-[#172019] disabled:opacity-50">{sendingOffer ? 'Sending offer…' : 'Send offer to club'}</button>
            </form>
          </section>
        </div>
      )}
    </section>
  )
}

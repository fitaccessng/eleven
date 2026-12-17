import { AtSign, Building2, ShieldCheck, UserRound } from 'lucide-react'
import { StateMessage } from '../../components/common/StateMessage'
import { useApi } from '../../hooks/useApi'
import { useCurrency } from '../../hooks/useCurrency'
import { currencyCodes, type CurrencyCode } from '../../services/currency'

interface Identity {
  subject: string
  email: string | null
  role: string
  organisation_id: number | null
}

interface Organisation {
  id: number
  name: string
  city: string | null
  country: string | null
  level: number
}

export function Profile() {
  const { data: identity, loading, error } = useApi<Identity>('/auth/me')
  const { data: organisations } = useApi<Organisation[]>('/organisations')
  const { currency, setCurrency, loading: currencyLoading } = useCurrency()
  const organisation = organisations?.find((club) => club.id === identity?.organisation_id)

  return (
    <section className="mx-auto max-w-5xl space-y-6">
      <header className="rounded-2xl border border-[#34423C] bg-[radial-gradient(ellipse_at_85%_0%,rgba(183,221,122,.14),transparent_38%),linear-gradient(125deg,#17211f,#111918_62%,#12231b)] p-6 sm:p-8">
        <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#B7DD7A]">Account</p>
        <h1 className="mt-2 font-display text-4xl font-bold text-[#F0EEE7]">Profile</h1>
        <p className="mt-2 text-sm text-[#A7B2A9]">Your signed-in account and club affiliation.</p>
      </header>

      {loading && <StateMessage title="Loading your profile" />}
      {error && <StateMessage tone="error" title="Profile unavailable" detail={error} />}
      {!loading && !error && identity && (
        <div className="grid gap-4 md:grid-cols-2">
          <article className="rounded-2xl border border-[#34423C] bg-[#121B19] p-5 sm:p-6">
            <div className="flex items-center gap-2 text-[#B7DD7A]"><UserRound size={17} /><h2 className="font-display text-lg font-bold text-[#F0EEE7]">Account details</h2></div>
            <dl className="mt-5 space-y-4">
              <div>
                <dt className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.16em] text-[#91A098]"><AtSign size={13} />Email</dt>
                <dd className="mt-1 break-all text-sm font-semibold text-[#E4E8DE]">{identity.email ?? 'No email on file'}</dd>
              </div>
              <div>
                <dt className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.16em] text-[#91A098]"><ShieldCheck size={13} />Account role</dt>
                <dd className="mt-1 text-sm font-semibold capitalize text-[#E4E8DE]">{identity.role}</dd>
              </div>
              <div>
                <dt className="text-[10px] font-bold uppercase tracking-[0.16em] text-[#91A098]">Account ID</dt>
                <dd className="mt-1 break-all font-mono text-xs text-[#C8D1C8]">{identity.subject}</dd>
              </div>
              <div>
                <dt className="text-[10px] font-bold uppercase tracking-[0.16em] text-[#91A098]">Display currency</dt>
                <dd className="mt-2">
                  <select
                    value={currency}
                    disabled={currencyLoading}
                    onChange={(event) => void setCurrency(event.target.value as CurrencyCode)}
                    className="w-full rounded-lg border border-[#34423C] bg-[#0A1211] px-3 py-2 text-sm text-white"
                  >
                    {currencyCodes.map((code) => <option key={code} value={code}>{code}</option>)}
                  </select>
                </dd>
              </div>
            </dl>
          </article>

          <article className="rounded-2xl border border-[#34423C] bg-[#121B19] p-5 sm:p-6">
            <div className="flex items-center gap-2 text-[#B7DD7A]"><Building2 size={17} /><h2 className="font-display text-lg font-bold text-[#F0EEE7]">Organisation</h2></div>
            {organisation ? (
              <dl className="mt-5 space-y-4">
                <div><dt className="text-[10px] font-bold uppercase tracking-[0.16em] text-[#91A098]">Club</dt><dd className="mt-1 text-sm font-semibold text-[#E4E8DE]">{organisation.name}</dd></div>
                <div><dt className="text-[10px] font-bold uppercase tracking-[0.16em] text-[#91A098]">Location</dt><dd className="mt-1 text-sm text-[#C8D1C8]">{[organisation.city, organisation.country].filter(Boolean).join(', ') || 'Not set'}</dd></div>
                <div><dt className="text-[10px] font-bold uppercase tracking-[0.16em] text-[#91A098]">Club level</dt><dd className="mt-1 font-mono text-sm font-bold text-[#B7DD7A]">{organisation.level}</dd></div>
              </dl>
            ) : (
              <p className="mt-5 text-sm text-[#91A098]">No organisation is linked to this account.</p>
            )}
          </article>
        </div>
      )}
    </section>
  )
}

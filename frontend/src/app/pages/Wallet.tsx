import { ArrowDownLeft, ArrowUpRight, CircleDollarSign, History, Shield } from 'lucide-react'
import { Link } from 'react-router-dom'
import { StateMessage } from '../../components/common/StateMessage'
import { useCurrency } from '../../hooks/useCurrency'
import { formatUsdAmount } from '../../services/currency'
import { useApi } from '../../hooks/useApi'

interface WalletData {
  organisation: {
    name: string
    cash_balance_usd: number
    scout_credits: number
  }
  recent_transactions: {
    id: number
    amount_usd: number
    category: string
    description: string
    created_at: string
  }[]
}



export function Wallet() {
  const { currency } = useCurrency()
  const { data, loading, error } = useApi<WalletData>('/organisations/mine')

  return (
    <section className="mx-auto max-w-6xl space-y-6">
      <header className="rounded-2xl border border-[#34423C] bg-[radial-gradient(ellipse_at_85%_0%,rgba(183,221,122,.14),transparent_38%),linear-gradient(125deg,#17211f,#111918_62%,#12231b)] p-6 sm:p-8">
        <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#B7DD7A]">Club finance · USD</p>
        <h1 className="mt-2 font-display text-4xl font-bold text-[#F0EEE7]">Club Wallet</h1>
        <p className="mt-2 text-sm text-[#A7B2A9]">Cash balance and football operations credits for {data?.organisation.name ?? 'your organisation'}.</p>
      </header>
      {loading && <StateMessage title="Loading club balance" />}
      {error && <StateMessage tone="error" title="Wallet unavailable" detail={error} />}
      {data && (
        <>
          <div className="grid gap-4 sm:grid-cols-2">
            <article className="rounded-2xl border border-[#B7DD7A]/20 bg-[#121B19] p-5 sm:p-6">
              <p className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.16em] text-[#B7DD7A]"><CircleDollarSign size={16} />Club cash balance</p>
              <p className="mt-4 font-mono text-3xl font-bold text-[#F0EEE7]">{formatUsdAmount(data.organisation.cash_balance_usd, currency)}</p>
              <p className="mt-2 text-xs text-[#91A098]">USD available for accepted transfer and loan agreements.</p>
            </article>
            <article className="rounded-2xl border border-[#34423C] bg-[#121B19] p-5 sm:p-6">
              <p className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.16em] text-[#91A098]"><Shield size={16} />Scouting credits</p>
              <p className="mt-4 font-mono text-3xl font-bold text-[#E4E8DE]">{data.organisation.scout_credits.toLocaleString()} SC</p>
              <p className="mt-2 text-xs text-[#91A098]">A separate scouting resource; not interchangeable with USD.</p>
            </article>
          </div>
          <section className="rounded-2xl border border-[#34423C] bg-[#121B19] p-5">
            <div className="flex items-center justify-between gap-3">
              <h2 className="flex items-center gap-2 font-display text-lg font-bold text-[#F0EEE7]"><History size={17} className="text-[#B7DD7A]" />Latest transactions</h2>
              <Link to="/finance/transactions" className="text-xs font-bold text-[#B7DD7A] hover:text-white">View all →</Link>
            </div>
            {data.recent_transactions.length === 0 ? (
              <p className="mt-4 rounded-lg border border-dashed border-white/10 p-4 text-sm text-[#91A098]">No cash transactions recorded yet.</p>
            ) : (
              <ul className="mt-4 divide-y divide-white/[0.05]">
                {data.recent_transactions.map((transaction) => (
                  <li key={transaction.id} className="flex items-center gap-3 py-3">
                    {transaction.amount_usd >= 0 ? <ArrowDownLeft size={16} className="text-[#B7DD7A]" /> : <ArrowUpRight size={16} className="text-[#D9B986]" />}
                    <span className="min-w-0 flex-1"><span className="block truncate text-xs font-semibold text-[#C8D1C8]">{transaction.description}</span><span className="mt-1 block text-[10px] text-[#748078]">{new Date(transaction.created_at).toLocaleString()}</span></span>
                    <b className={`font-mono text-xs ${transaction.amount_usd >= 0 ? 'text-[#B7DD7A]' : 'text-[#D9B986]'}`}>{transaction.amount_usd >= 0 ? '+' : '−'}{formatUsdAmount(Math.abs(transaction.amount_usd), currency)}</b>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </section>
  )
}

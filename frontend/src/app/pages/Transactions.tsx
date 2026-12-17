import { useState } from 'react'
import { MessageNotice } from '../../components/common/MessageModal'
import { ArrowDownLeft, ArrowUpRight, History } from 'lucide-react'
import { StateMessage } from '../../components/common/StateMessage'
import { api } from '../../services/api'
import { useCurrency } from '../../hooks/useCurrency'
import { formatUsdAmount } from '../../services/currency'
import { useApi } from '../../hooks/useApi'

interface Transaction {
  id: number
  player_id: number | null
  deal_id: number | null
  amount_usd: number
  category: string
  description: string
  created_at: string
}



export function Transactions() {
  const { currency } = useCurrency()
  const { data, loading, error } = useApi<Transaction[]>('/organisations/mine/transactions')

  async function reload() {
    setRefreshError('')
    try {
      setSnapshot(await api.get<Transaction[]>('/organisations/mine/transactions'))
    } catch (reason) {
      setRefreshError(reason instanceof Error ? reason.message : 'Unable to refresh the transaction ledger.')
    }
  }
  const [snapshot, setSnapshot] = useState<Transaction[] | null>(null)
  const [refreshError, setRefreshError] = useState('')
  const transactions = snapshot ?? data ?? []

  return (
    <section className="mx-auto max-w-5xl space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4 rounded-2xl border border-[#34423C] bg-[radial-gradient(ellipse_at_85%_0%,rgba(183,221,122,.14),transparent_38%),linear-gradient(125deg,#17211f,#111918_62%,#12231b)] p-6 sm:p-8">
        <div><p className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#B7DD7A]">Finance ledger</p><h1 className="mt-2 font-display text-4xl font-bold text-[#F0EEE7]">Transactions</h1><p className="mt-2 text-sm text-[#A7B2A9]">Recorded club income and expenses in USD.</p></div>
        <button type="button" onClick={() => void reload()} className="rounded-lg border border-white/15 px-3 py-2 text-xs font-bold text-[#E4E8DE] hover:bg-white/5">Refresh ledger</button>
      </header>
      {refreshError && <MessageNotice message={refreshError} tone="error" />}
      {loading && !snapshot && <StateMessage title="Loading transaction ledger" />}
      {error && !snapshot && <StateMessage tone="error" title="Transactions unavailable" detail={error} />}
      {!loading && !error && transactions.length === 0 && (
        <div className="rounded-2xl border border-dashed border-[#34423C] bg-[#121B19] p-8 text-center">
          <History size={22} className="mx-auto text-[#748078]" /><p className="mt-3 font-display text-lg font-bold text-[#E4E8DE]">No transactions recorded</p><p className="mt-1 text-sm text-[#91A098]">Accepted transfer and loan agreements will be listed here with their fees.</p>
        </div>
      )}
      {transactions.length > 0 && (
        <div className="overflow-hidden rounded-2xl border border-[#34423C] bg-[#121B19]">
          <div className="grid grid-cols-[minmax(0,1fr)_100px] gap-3 border-b border-white/[0.07] px-4 py-3 text-[9px] font-bold uppercase tracking-[0.15em] text-[#748078] sm:grid-cols-[minmax(0,1fr)_150px_120px]"><span>Transaction</span><span className="hidden sm:block">Date</span><span className="text-right">Amount</span></div>
          <ul className="divide-y divide-white/[0.05]">
            {transactions.map((transaction) => (
              <li key={transaction.id} className="grid grid-cols-[minmax(0,1fr)_100px] items-center gap-3 px-4 py-3 sm:grid-cols-[minmax(0,1fr)_150px_120px]">
                <span className="flex min-w-0 items-center gap-2.5">
                  {transaction.amount_usd >= 0 ? <ArrowDownLeft size={15} className="shrink-0 text-[#B7DD7A]" /> : <ArrowUpRight size={15} className="shrink-0 text-[#D9B986]" />}
                  <span className="min-w-0"><span className="block truncate text-xs font-semibold text-[#E4E8DE]">{transaction.description}</span><span className="mt-1 block text-[9px] capitalize text-[#748078]">{transaction.category.replaceAll('_', ' ')}</span></span>
                </span>
                <time dateTime={transaction.created_at} className="hidden text-[10px] text-[#91A098] sm:block">{new Date(transaction.created_at).toLocaleString()}</time>
                <b className={`text-right font-mono text-xs ${transaction.amount_usd >= 0 ? 'text-[#B7DD7A]' : 'text-[#D9B986]'}`}>{transaction.amount_usd >= 0 ? '+' : '−'}{formatUsdAmount(Math.abs(transaction.amount_usd), currency)}</b>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}

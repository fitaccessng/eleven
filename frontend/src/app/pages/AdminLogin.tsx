import { FormEvent, useState } from 'react'
import { MessageNotice } from '../../components/common/MessageModal'
import { Shield, ArrowRight } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { api } from '../../services/api'

export function AdminLogin() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setLoading(true)
    setError('')
    try {
      const result = await api.post<{ access_token: string }>('/auth/admin/login', { email, password })
      localStorage.setItem('elevenquest_token', result.access_token)
      navigate('/admin')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Admin login failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="grid min-h-screen place-items-center bg-[#090d12] px-4 text-slate-100">
      <section className="w-full max-w-md rounded-2xl border border-white/[0.08] bg-[#0d1318] p-6 shadow-2xl">
        <div className="flex items-center gap-3">
          <div className="grid h-11 w-11 place-items-center rounded-xl bg-[#B7DD7A] text-[#172019]"><Shield size={21} /></div>
          <div><p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#B7DD7A]">ELEVENQUEST</p><h1 className="mt-1 font-display text-2xl font-black">Administrator Login</h1></div>
        </div>
        <form onSubmit={submit} className="mt-6 space-y-4">
          <label className="block text-xs font-bold text-slate-400">Admin email<input required type="email" value={email} onChange={(event) => setEmail(event.target.value)} className="mt-2 w-full rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-3 text-sm text-white outline-none focus:border-[#B7DD7A]" /></label>
          <label className="block text-xs font-bold text-slate-400">Password<input required type="password" value={password} onChange={(event) => setPassword(event.target.value)} className="mt-2 w-full rounded-lg border border-white/[0.08] bg-[#090d12] px-3 py-3 text-sm text-white outline-none focus:border-[#B7DD7A]" /></label>
          {error && <MessageNotice message={error} tone="error" />}
          <button type="submit" disabled={loading} className="flex w-full items-center justify-center gap-2 rounded-lg bg-[#B7DD7A] px-4 py-3 text-sm font-black text-[#172019] disabled:opacity-50">{loading ? 'Signing in…' : 'Enter Admin Dashboard'}<ArrowRight size={16} /></button>
        </form>
      </section>
    </main>
  )
}

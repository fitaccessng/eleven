import { useEffect, useState } from 'react'
import { api } from '../services/api'
import type { CurrencyCode } from '../services/currency'

interface IdentityCurrency {
  preferred_currency?: CurrencyCode
}

export function useCurrency() {
  const [currency, setCurrencyState] = useState<CurrencyCode>('USD')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    api.get<IdentityCurrency>('/auth/me')
      .then((identity) => {
        if (!active) return
        const selected = identity.preferred_currency ?? 'USD'
        setCurrencyState(selected)
        localStorage.setItem('elevenquest_currency', selected)
      })
      .catch(() => {
        const cached = localStorage.getItem('elevenquest_currency') as CurrencyCode | null
        if (cached) setCurrencyState(cached)
      })
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [])

  async function setCurrency(next: CurrencyCode) {
    await api.put('/auth/currency', { currency: next })
    setCurrencyState(next)
    localStorage.setItem('elevenquest_currency', next)
  }

  return { currency, setCurrency, loading }
}

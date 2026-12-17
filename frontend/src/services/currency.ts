export type CurrencyCode = 'USD' | 'EUR' | 'GBP' | 'NGN' | 'ZAR' | 'CAD' | 'AUD' | 'JPY' | 'CNY' | 'SGD'

export interface Conversion {
  amount_usd: number
  currency: CurrencyCode
  exchange_rate: number
  converted_amount: number
  symbol: string
  decimals: number
  locale: string
  rates_updated_at: number
}

export const currencyCodes: CurrencyCode[] = ['USD', 'EUR', 'GBP', 'NGN', 'ZAR', 'CAD', 'AUD', 'JPY', 'CNY', 'SGD']

export function formatUsdAmount(amountUsd: number, currency: CurrencyCode = 'USD') {
  const localeByCurrency: Record<CurrencyCode, string> = {
    USD: 'en-US', EUR: 'de-DE', GBP: 'en-GB', NGN: 'en-NG', ZAR: 'en-ZA', CAD: 'en-CA', AUD: 'en-AU', JPY: 'ja-JP', CNY: 'zh-CN', SGD: 'en-SG',
  }
  const decimals = currency === 'JPY' ? 0 : 2
  return new Intl.NumberFormat(localeByCurrency[currency], {
    style: 'currency',
    currency,
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(amountUsd)
}

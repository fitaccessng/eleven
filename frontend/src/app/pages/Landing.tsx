import { FormEvent, useEffect, useState } from 'react'
import { MessageNotice } from '../../components/common/MessageModal'
import { ArrowRight, Eye, EyeOff, LocateFixed, Play, ShieldCheck, X } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { ClubCrest, type ClubCrestStyle } from '../../components/common/ClubCrest'
import { ApiError, api } from '../../services/api'
import { currencyCodes, type CurrencyCode } from '../../services/currency'

interface AuthResponse {
  access_token: string
}

export function Landing() {
  const navigate = useNavigate()
  const [authMode, setAuthMode] = useState<'register' | 'login' | 'forgot' | 'reset' | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const [crestStyle, setCrestStyle] = useState<ClubCrestStyle>('shield-green')
  const [crestData, setCrestData] = useState('')
  const [locationStatus, setLocationStatus] = useState('')
  const [resetToken, setResetToken] = useState('')
  const [resetEmail, setResetEmail] = useState('')
  const [preferredCurrency, setPreferredCurrency] = useState<CurrencyCode>('USD')
  const [detectedCity, setDetectedCity] = useState('')
  const [detectedCountry, setDetectedCountry] = useState('')

  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    const token = params.get('reset_token')
    const email = params.get('email')
    if (token && email) {
      setResetToken(token)
      setResetEmail(email)
      setAuthMode('reset')
    }
  }, [])

  async function submitAuth(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setLoading(true)
    const form = new FormData(event.currentTarget)
    const email = String(form.get('email') ?? resetEmail)
    const password = String(form.get('password') ?? '')

    try {
      if (authMode === 'register') {
        const response = await api.post<AuthResponse>('/auth/register', {
          email,
          password,
          club_name: String(form.get('clubName')),
          city: String(form.get('city') ?? '') || null,
          country: String(form.get('country') ?? '') || null,
          crest_style: crestStyle,
          crest_data: crestData || null,
          preferred_currency: preferredCurrency,
        })
        localStorage.setItem('elevenquest_token', response.access_token)
        setAuthMode(null)
        navigate('/dashboard')
      } else if (authMode === 'login') {
        const response = await api.post<AuthResponse>('/auth/login', { email, password })
        localStorage.setItem('elevenquest_token', response.access_token)
        setAuthMode(null)
        navigate('/dashboard')
      } else if (authMode === 'forgot') {
        const response = await api.post<{ message: string; reset_token?: string | null }>('/auth/password-reset/request', { email })
        setResetEmail(email)
        if (response.reset_token) {
          setResetToken(response.reset_token)
          setAuthMode('reset')
        } else {
          setError(response.message)
        }
      } else if (authMode === 'reset') {
        await api.post('/auth/password-reset/complete', {
          email: String(form.get('email') ?? resetEmail),
          token: String(form.get('token') ?? resetToken),
          new_password: String(form.get('newPassword')),
        })
        setError('Password changed. You can now log in.')
        setAuthMode('login')
      }
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 409 && authMode === 'register') {
        setResetEmail(email)
        setError('An account already exists for this email. Log in or reset your password.')
        setAuthMode('login')
      } else {
        setError(caught instanceof Error ? caught.message : 'Authentication failed')
      }
    } finally {
      setLoading(false)
    }
  }

  async function applyDetectedLocation(city: string, country: string) {
    setDetectedCity(city)
    setDetectedCountry(country)
    setLocationStatus(city ? `Location set to ${city}${country ? `, ${country}` : ''}.` : 'Could not identify a nearby city.')
  }

  async function detectLocation() {
    setLocationStatus('Detecting your city...')

    try {
      const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone || ''
      const timezoneCity = timezone.includes('/') ? timezone.split('/').pop()?.replace(/_/g, ' ') : ''
      const timezoneCountry = timezone.startsWith('Europe/London') ? 'United Kingdom' : timezone.startsWith('Europe/') ? 'Europe' : timezone.startsWith('America/New_York') ? 'United States' : timezone.startsWith('America/') ? 'Americas' : timezone.startsWith('Africa/Lagos') ? 'Nigeria' : timezone.startsWith('Africa/') ? 'Africa' : timezone.startsWith('Asia/') ? 'Asia' : ''
      if (timezoneCity && !['UTC', 'GMT'].includes(timezoneCity)) {
        setDetectedCity(timezoneCity)
      }
      if (timezoneCountry) setDetectedCountry(timezoneCountry)
    } catch {
      // Browser timezone is optional fallback data.
    }

    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(async ({ coords }) => {
        try {
          const result = await api.get<{ city: string; country: string }>(
            `/location/reverse?latitude=${coords.latitude}&longitude=${coords.longitude}`,
          )
          await applyDetectedLocation(result.city, result.country)
        } catch {
          try {
            const result = await api.get<{ city: string; country: string }>('/location/ip')
            await applyDetectedLocation(result.city, result.country)
          } catch {
            setLocationStatus('Could not look up your location. Enter your city manually.')
          }
        }
      }, async () => {
        try {
          const result = await api.get<{ city: string; country: string }>('/location/ip')
          await applyDetectedLocation(result.city, result.country)
        } catch {
          setLocationStatus(detectedCity ? `We prefilled ${detectedCity}${detectedCountry ? `, ${detectedCountry}` : ''}. You can edit it before creating the club.` : 'Location permission was denied. Enter your city manually.')
        }
      }, { enableHighAccuracy: false, timeout: 12000, maximumAge: 300000 })
      return
    }

    try {
      const result = await api.get<{ city: string; country: string }>('/location/ip')
      await applyDetectedLocation(result.city, result.country)
    } catch {
      setLocationStatus('Location detection is unavailable. Enter your city manually.')
    }
  }

  function chooseCrestFile(file?: File) {
    if (!file) return
    if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type) || file.size > 250 * 1024) {
      setError('Choose a PNG, JPEG, or WebP crest under 250 KB.')
      return
    }
    const reader = new FileReader()
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        setCrestData(reader.result)
        setError('')
      }
    }
    reader.onerror = () => setError('Could not read the crest image.')
    reader.readAsDataURL(file)
  }

  return (
    <main className="min-h-screen overflow-hidden bg-[#09101a] text-white">
      <header className="relative z-20 mx-auto flex max-w-7xl items-center justify-between px-6 py-6">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#21C76A] text-[#00210C]">
            <ShieldCheck size={24} />
          </div>
          <div>
            <p className="font-display text-lg font-bold">ELEVENQUEST</p>
            <p className="text-[10px] font-bold tracking-[0.18em] text-[#21C76A]">FOOTBALL SCOUTING SIMULATION</p>
          </div>
        </div>
        <button onClick={() => setAuthMode('login')} className="rounded-lg border border-[#2C313A] px-4 py-2.5 text-sm font-bold text-[#A7ABB6] hover:border-[#21C76A] hover:text-white">
          Login
        </button>
      </header>

      <section className="relative mx-auto grid min-h-[calc(100vh-92px)] max-w-7xl items-center gap-10 px-6 pb-12 lg:grid-cols-[0.92fr_1.08fr]">
        <div className="relative z-10">
          <p className="text-xs font-bold uppercase tracking-[0.24em] text-[#21C76A]">Scout. Develop. Compete.</p>
          <h1 className="mt-5 max-w-xl font-display text-5xl font-black leading-[0.95] sm:text-7xl">
            Build your grassroots squad.
          </h1>
          <p className="mt-6 max-w-xl text-lg leading-8 text-[#A7ABB6]">
            Discover overlooked talent, shape a football academy and turn local prospects into legends.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <button onClick={() => setAuthMode('register')} className="flex items-center gap-2 rounded-lg bg-[#21C76A] px-5 py-3.5 font-bold text-[#00210C] hover:bg-[#35d97d]">
              Start now <ArrowRight size={18} />
            </button>
            <button onClick={() => setAuthMode('login')} className="rounded-lg border border-[#2C313A] px-5 py-3.5 font-bold text-white hover:border-[#21C76A]">
              Login
            </button>
          </div>
        </div>

        <div className="relative min-h-[560px] overflow-hidden rounded-[32px] border border-[#25334a] bg-[#102318] shadow-[0_30px_100px_rgba(0,0,0,0.45)]">
          <div className="absolute inset-0 opacity-90" style={{ backgroundImage: 'linear-gradient(90deg, transparent 49.5%, rgba(255,255,255,.09) 49.5%, rgba(255,255,255,.09) 50.5%, transparent 50.5%), repeating-linear-gradient(90deg,#174d31 0,#174d31 8.333%,#1d5a38 8.333%,#1d5a38 16.666%)' }} />
          <div className="absolute left-1/2 top-1/2 h-32 w-32 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white/20" />
          <div className="absolute left-0 top-1/2 h-40 w-20 -translate-y-1/2 border-y-2 border-r-2 border-white/20" />
          <div className="absolute right-0 top-1/2 h-40 w-20 -translate-y-1/2 border-y-2 border-l-2 border-white/20" />
          {[
            ['GK', 12, 50], ['CB', 30, 38], ['CB', 30, 62], ['LM', 48, 24], ['CM', 50, 50], ['RM', 48, 76], ['ST', 72, 50],
          ].map(([label, left, top]) => (
            <div key={`${label}-${left}-${top}`} className="absolute flex h-9 w-9 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border-2 border-white bg-[#21C76A] text-[9px] font-black text-[#092312] shadow-lg" style={{ left: `${left}%`, top: `${top}%` }}>
              {label}
            </div>
          ))}
          <div className="absolute bottom-5 left-5 right-5 flex items-center justify-between rounded-xl border border-white/10 bg-[#09101a]/90 px-4 py-3 backdrop-blur">
            <div>
              <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#21C76A]">Live simulation</p>
              <p className="mt-1 text-sm font-bold">Local Academy 2 - 1 Northside</p>
            </div>
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-[#21C76A] text-[#00210C]"><Play size={17} fill="currentColor" /></div>
          </div>
        </div>
      </section>

      {authMode && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <div className="max-h-[92vh] w-full max-w-xl overflow-y-auto rounded-2xl border border-[#2C313A] bg-[#141C27] p-6 shadow-2xl">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#21C76A]">ELEVENQUEST</p>
                <h2 className="mt-1 text-2xl font-bold">
                  {authMode === 'register' ? 'Create your club' : authMode === 'login' ? 'Welcome back' : authMode === 'forgot' ? 'Reset password' : 'Choose a new password'}
                </h2>
              </div>
              <button onClick={() => setAuthMode(null)} className="rounded-lg p-2 text-[#A7ABB6] hover:bg-[#1C2635]" aria-label="Close"><X size={18} /></button>
            </div>
            <form className="mt-6 space-y-4" onSubmit={submitAuth}>
              {(authMode === 'register' || authMode === 'login' || authMode === 'forgot' || authMode === 'reset') && (
                <label className="block text-sm font-bold">Email
                  <input name="email" type="email" required defaultValue={resetEmail} className="mt-2 w-full rounded-lg border border-[#2C313A] bg-[#0B1018] px-3 py-3 outline-none focus:border-[#21C76A]" />
                </label>
              )}
              {authMode === 'register' && (
                <>
                  <label className="block text-sm font-bold">Preferred currency
                    <select value={preferredCurrency} onChange={(event) => setPreferredCurrency(event.target.value as CurrencyCode)} className="mt-2 w-full rounded-lg border border-[#2C313A] bg-[#0B1018] px-3 py-3 text-white outline-none focus:border-[#21C76A]">
                      {currencyCodes.map((code) => <option key={code} value={code}>{code}</option>)}
                    </select>
                    <span className="mt-1 block text-xs font-normal text-[#A7ABB6]">Economy stays based on USD; this only changes display formatting.</span>
                  </label>
                  <label className="block text-sm font-bold">Club name
                    <input name="clubName" required minLength={2} maxLength={100} placeholder="e.g. Riverside Rovers" className="mt-2 w-full rounded-lg border border-[#2C313A] bg-[#0B1018] px-3 py-3 outline-none focus:border-[#21C76A]" />
                  </label>
                  <div className="rounded-xl border border-[#2C313A] bg-[#0B1018] p-4">
                    <p className="text-sm font-bold">Club crest</p>
                    <p className="mt-1 text-xs text-[#A7ABB6]">Choose a crest or import a PNG, JPEG, or WebP image up to 250 KB.</p>
                    <div className="mt-3 flex flex-wrap gap-2">
                      {[
                        ['shield-green', 'Academy', 'Classic shield · emerald and gold'],
                        ['round-blue', 'Athletic', 'Roundel · blue with star'],
                        ['classic-red', 'Heritage', 'Striped shield · red and cream'],
                        ['gold-star', 'United', 'Starburst · gold and laurel'],
                      ].map(([style, label, description]) => (
                        <button key={style} type="button" aria-pressed={crestStyle === style}
                          onClick={() => { setCrestStyle(style as ClubCrestStyle); setCrestData('') }}
                          className={`flex min-w-[132px] flex-1 items-center gap-2 rounded-xl border p-2 text-left transition hover:-translate-y-0.5 ${crestStyle === style ? 'border-[#21C76A] bg-[#1C2635] text-white shadow-[0_0_20px_rgba(33,199,106,.12)]' : 'border-[#2C313A] text-[#A7ABB6] hover:border-white/30'}`}>
                          <ClubCrest style={style} className="h-12 w-10" />
                          <span className="min-w-0">
                            <span className="block text-xs font-bold">{label}</span>
                            <span className="mt-0.5 block text-[9px] leading-3 text-[#A7ABB6]">{description}</span>
                          </span>
                        </button>
                      ))}
                    </div>
                    <label className="mt-3 inline-flex cursor-pointer items-center rounded-lg border border-[#2C313A] px-3 py-2 text-xs font-bold text-[#A7ABB6] hover:border-[#21C76A]">
                      Import crest
                      <input type="file" accept="image/png,image/jpeg,image/webp" className="sr-only" onChange={(event) => chooseCrestFile(event.target.files?.[0])} />
                    </label>
                    <div className="mt-4 flex items-center gap-3 rounded-lg border border-white/5 bg-[#111923] p-3">
                      <ClubCrest style={crestStyle} image={crestData || null} className="h-16 w-14" />
                      <div>
                        <p className="text-xs font-bold text-white">{crestData ? 'Imported crest preview' : 'Selected crest preview'}</p>
                        <p className="mt-1 text-[11px] text-[#A7ABB6]">This badge will represent your club.</p>
                      </div>
                    </div>
                  </div>
                  <div className="grid gap-3 sm:grid-cols-2">
                    <label className="block text-sm font-bold">City
                      <input name="city" value={detectedCity} onChange={(event) => setDetectedCity(event.target.value)} maxLength={100} placeholder="Your city" className="mt-2 w-full rounded-lg border border-[#2C313A] bg-[#0B1018] px-3 py-3 outline-none focus:border-[#21C76A]" />
                    </label>
                    <label className="block text-sm font-bold">Country
                      <input name="country" value={detectedCountry} onChange={(event) => setDetectedCountry(event.target.value)} maxLength={100} placeholder="Your country" className="mt-2 w-full rounded-lg border border-[#2C313A] bg-[#0B1018] px-3 py-3 outline-none focus:border-[#21C76A]" />
                    </label>
                  </div>
                  <button type="button" onClick={detectLocation} className="inline-flex items-center gap-2 text-xs font-bold text-[#21C76A]">
                    <LocateFixed size={15} /> Detect my city
                  </button>
                  {locationStatus && <p className="text-xs text-[#A7ABB6]">{locationStatus}</p>}
                </>
              )}
              {(authMode === 'login' || authMode === 'register') && (
                <label className="block text-sm font-bold">Password
                  <span className="relative mt-2 block">
                    <input name="password" type={showPassword ? 'text' : 'password'} required minLength={8} className="w-full rounded-lg border border-[#2C313A] bg-[#0B1018] px-3 py-3 pr-12 outline-none focus:border-[#21C76A]" />
                    <button type="button" onClick={() => setShowPassword((value) => !value)} aria-label={showPassword ? 'Hide password' : 'Show password'} className="absolute right-3 top-1/2 -translate-y-1/2 text-[#A7ABB6]">
                      {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                    </button>
                  </span>
                </label>
              )}
              {authMode === 'forgot' && <p className="text-sm text-[#A7ABB6]">We’ll send a secure reset link if an account matches this email.</p>}
              {authMode === 'reset' && (
                <>
                  <label className="block text-sm font-bold">Reset token
                    <input name="token" required minLength={20} defaultValue={resetToken} className="mt-2 w-full rounded-lg border border-[#2C313A] bg-[#0B1018] px-3 py-3 outline-none focus:border-[#21C76A]" />
                  </label>
                  <label className="block text-sm font-bold">New password
                    <span className="relative mt-2 block">
                      <input name="newPassword" type={showPassword ? 'text' : 'password'} required minLength={8} className="w-full rounded-lg border border-[#2C313A] bg-[#0B1018] px-3 py-3 pr-12 outline-none focus:border-[#21C76A]" />
                      <button type="button" onClick={() => setShowPassword((value) => !value)} aria-label={showPassword ? 'Hide password' : 'Show password'} className="absolute right-3 top-1/2 -translate-y-1/2 text-[#A7ABB6]">
                        {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                      </button>
                    </span>
                  </label>
                </>
              )}
              {error && <MessageNotice message={error} tone="error" />}
              <button disabled={loading} className="w-full rounded-lg bg-[#21C76A] px-4 py-3 font-bold text-[#00210C] disabled:opacity-60">
                {loading ? 'Please wait...' : authMode === 'register' ? 'Create club account' : authMode === 'login' ? 'Login' : authMode === 'forgot' ? 'Send reset link' : 'Change password'}
              </button>
              {authMode === 'login' && (
                <button type="button" onClick={() => { setError(''); setAuthMode('forgot') }} className="w-full text-center text-sm font-bold text-[#21C76A]">Forgot password?</button>
              )}
              {(authMode === 'login' || authMode === 'register') && (
                <button type="button" onClick={() => { setError(''); setAuthMode(authMode === 'login' ? 'register' : 'login') }} className="w-full text-center text-xs text-[#A7ABB6]">
                  {authMode === 'login' ? 'New to ELEVENQUEST? Create your club' : 'Already registered? Login'}
                </button>
              )}
            </form>
          </div>
        </div>
      )}
    </main>
  )
}

import { useEffect, useState, type ComponentType, type FormEvent } from 'react'
import { MessageNotice } from '../../components/common/MessageModal'
import { PlayerPortrait } from '../../components/common/PlayerPortrait'
import {
  Activity,
  AlertTriangle,
  ArrowLeft,
  Award,
  Cpu,
  Crosshair,
  Footprints,
  Shield,
  Sparkles,
  Target,
  TrendingUp,
  UserCheck,
  Zap,
} from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { useApi } from '../../hooks/useApi'
import { useCurrency } from '../../hooks/useCurrency'
import { formatUsdAmount, type CurrencyCode } from '../../services/currency'
import { api } from '../../services/api'

interface PlayerAttribute {
  passing: number
  shooting: number
  dribbling: number
  defending: number
  physicality: number
  pace: number
  stamina: number
  strength: number
  vision: number
  composure: number
  first_touch: number
  heading: number
  goalkeeping: number
  goalkeeping_handling: number
  goalkeeping_reflexes: number
}

interface PlayerPosition {
  position: string
  familiarity: number
  is_primary: boolean
}

interface PlayerStyle {
  style: string
  suitability: number
}

interface EngineReport {
  assumptions: Record<string, unknown>
  engines: Record<string, unknown>
}

interface EngineRun {
  engine: string
  output: unknown
  created_at: string
}

interface Identity {
  role: string
}

interface Player {
  id: number
  first_name: string
  last_name: string
  age: number
  nationality: string
  preferred_foot: string
  current_ability: number
  portrait_url: string | null
  attributes: PlayerAttribute | null
  positions: PlayerPosition[]
  styles: PlayerStyle[]
  engine_report: EngineReport | null
  engine_runs?: EngineRun[]
}

const attributeGroups: {
  label: string
  subtitle: string
  icon: typeof Crosshair
  keys: (keyof PlayerAttribute)[]
}[] = [
  {
    label: 'On the Ball',
    subtitle: 'Technical control & distribution',
    icon: Crosshair,
    keys: ['passing', 'dribbling', 'first_touch', 'vision'],
  },
  {
    label: 'End Product',
    subtitle: 'Goal threat & aerial dominance',
    icon: Target,
    keys: ['shooting', 'heading'],
  },
  {
    label: 'Without the Ball',
    subtitle: 'Defensive IQ & press resistance',
    icon: Shield,
    keys: ['defending', 'composure'],
  },
  {
    label: 'Athletic Profile',
    subtitle: 'Physical conditioning & output',
    icon: Zap,
    keys: ['pace', 'stamina', 'strength', 'physicality'],
  },
  {
    label: 'Goalkeeping',
    subtitle: 'Shot-stopping & handling',
    icon: Footprints,
    keys: ['goalkeeping', 'goalkeeping_handling', 'goalkeeping_reflexes'],
  },
]

const numberFormat = new Intl.NumberFormat('en', { maximumFractionDigits: 1 })

function formatLabel(value: string) {
  return value.replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase())
}

function asRecord(value: unknown): Record<string, unknown> {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {}
}

function displayNumber(value: unknown) {
  return typeof value === 'number' ? numberFormat.format(value) : '—'
}

function engineMetrics(value: unknown, prefix = ''): { label: string; value: string | number }[] {
  if (value === null || value === undefined) {
    return prefix ? [{ label: prefix, value: 'Not recorded' }] : []
  }
  if (Array.isArray(value)) {
    return value.flatMap((entry, index) =>
      engineMetrics(entry, `${prefix}${prefix ? ' · ' : ''}Item ${index + 1}`),
    )
  }
  if (typeof value === 'object') {
    const entries = Object.entries(value as Record<string, unknown>)
    if (!entries.length) return prefix ? [{ label: prefix, value: 'No recorded data' }] : []
    return entries.flatMap(([key, entry]) =>
      engineMetrics(entry, `${prefix}${prefix ? ' · ' : ''}${formatLabel(key)}`),
    )
  }
  if (typeof value === 'boolean') {
    return [{ label: prefix || 'Status', value: value ? 'Yes' : 'No' }]
  }
  if (typeof value === 'number' || typeof value === 'string') {
    return [{ label: prefix || 'Value', value }]
  }
  return []
}

const engineDossierGroups = [
  {
    title: 'Player profile',
    detail: 'Ability, attributes, positions and potential',
    engines: ['ability', 'attributes', 'positions', 'potential', 'player_validation'],
  },
  {
    title: 'Career & development',
    detail: 'Career record, progression and lifecycle projections',
    engines: ['career', 'development', 'progression', 'training', 'player_lifecycle', 'retirement'],
  },
  {
    title: 'Match analysis',
    detail: 'Performance, ratings and match-engine integration',
    engines: ['match_engine_integration', 'match_rating', 'performance', 'performance_calculator'],
  },
  {
    title: 'Condition & wellbeing',
    detail: 'Fitness, form, injury outlook and recovery',
    engines: ['fatigue', 'fitness', 'form', 'injuries', 'morale', 'recovery', 'personality_effects'],
  },
  {
    title: 'Market assessment',
    detail: 'Valuation and projected market trajectory',
    engines: ['valuation'],
  },
] as const

function ProgressBar({
  value,
  max = 100,
  heightClass = 'h-2',
}: {
  value: number
  max?: number
  heightClass?: string
}) {
  const safeMax = max > 0 ? max : 100
  const pct = Math.min(100, Math.max(0, (value / safeMax) * 100))
  const isElite = pct >= 75
  const isSolid = pct >= 60 && pct < 75

  const fillClass = isElite
    ? 'bg-gradient-to-r from-emerald-500 to-[#A8D76F]'
    : isSolid
      ? 'bg-gradient-to-r from-amber-500 to-amber-300'
      : 'bg-slate-500'

  return (
    <div
      className={`w-full overflow-hidden rounded-full bg-white/[0.08] ${heightClass}`}
      role="progressbar"
      aria-valuenow={Math.round(value)}
      aria-valuemin={0}
      aria-valuemax={safeMax}
    >
      <div
        className={`h-full rounded-full transition-all duration-500 ease-out ${fillClass}`}
        style={{ width: `${pct}%` }}
      />
    </div>
  )
}

function AttributeBar({ label, value }: { label: string; value: number }) {
  const grade = value >= 75 ? 'Elite' : value >= 60 ? 'Solid' : 'Dev'
  const gradeColor =
    value >= 75
      ? 'text-[#B9E78A]'
      : value >= 60
        ? 'text-amber-200'
        : 'text-slate-400'

  return (
    <div className="space-y-1.5 py-2.5">
      <div className="flex items-center justify-between gap-3">
        <span className="min-w-0 truncate text-sm font-medium text-slate-200">
          {formatLabel(label)}
        </span>
        <div className="flex shrink-0 items-center gap-2">
          <span className={`text-[10px] font-bold uppercase tracking-wider ${gradeColor}`}>
            {grade}
          </span>
          <span className="w-8 text-right font-mono text-xs font-bold tabular-nums text-white">
            {value}
          </span>
        </div>
      </div>
      <ProgressBar value={value} max={100} heightClass="h-2" />
    </div>
  )
}

function KpiMetric({
  label,
  value,
  note,
  progressValue,
  accent = false,
  icon: Icon,
}: {
  label: string
  value: string
  note: string
  progressValue?: number | null
  accent?: boolean
  icon?: ComponentType<{ size?: number; className?: string }>
}) {
  return (
    <div className="min-w-0 space-y-2 py-2">
      <div className="flex items-center justify-between gap-2">
        <p className="truncate text-[11px] font-semibold uppercase tracking-[0.14em] text-slate-400">
          {label}
        </p>
        {Icon && <Icon size={14} className={accent ? 'shrink-0 text-[#B7DD7A]' : 'shrink-0 text-slate-500'} />}
      </div>
      <p
        className={`truncate font-display text-2xl font-bold tracking-tight tabular-nums sm:text-3xl ${
          accent ? 'text-[#D8F3A8]' : 'text-white'
        }`}
      >
        {value}
      </p>
      {typeof progressValue === 'number' && !Number.isNaN(progressValue) && (
        <ProgressBar value={progressValue} max={100} heightClass="h-1.5" />
      )}
      <p className="truncate text-xs text-slate-400">{note}</p>
    </div>
  )
}

function EngineMetricList({
  value,
  currency,
}: {
  value: unknown
  currency: CurrencyCode
}) {
  const rows = engineMetrics(value)
  if (!rows.length) {
    return <p className="py-3 text-xs text-slate-500">No metrics recorded for this engine.</p>
  }

  return (
    <div className="divide-y divide-white/[0.06]">
      {rows.map((row, index) => {
        const isUsd =
          row.label.toLowerCase().includes('usd') ||
          row.label.toLowerCase().includes('market value')
        const numericVal = typeof row.value === 'number' ? row.value : null
        const formattedValue =
          numericVal !== null
            ? isUsd
              ? formatUsdAmount(numericVal, currency)
              : numberFormat.format(numericVal)
            : row.value

        const showBar =
          numericVal !== null &&
          !isUsd &&
          numericVal >= 0 &&
          numericVal <= 100

        return (
          <div key={`${row.label}-${index}`} className="space-y-1.5 py-2.5">
            <div className="flex items-baseline justify-between gap-4">
              <span className="min-w-0 break-words text-xs font-medium text-slate-300">
                {row.label}
              </span>
              <span className="shrink-0 font-mono text-xs font-semibold tabular-nums text-white">
                {formattedValue}
              </span>
            </div>
            {showBar && <ProgressBar value={numericVal} max={100} heightClass="h-1.5" />}
          </div>
        )
      })}
    </div>
  )
}

export function PlayerDetail() {
  const { playerId } = useParams()
  const { currency } = useCurrency()
  const { data: player, loading, error } = useApi<Player>(`/players/${playerId}`)
  const { data: identity } = useApi<Identity>('/auth/me')

  const [actionNotice, setActionNotice] = useState('')
  const [actionError, setActionError] = useState('')
  const [actionBusy, setActionBusy] = useState<'scouting' | 'buy' | 'loan' | null>(null)
  const [dealModal, setDealModal] = useState<'transfer' | 'loan' | null>(null)
  const [dealAmount, setDealAmount] = useState('')
  const [loanMonths, setLoanMonths] = useState('6')
  const [valuation, setValuation] = useState<{
    market_value: number
    estimated_potential: number
    development_trajectory: string
  } | null>(null)

  useEffect(() => {
    setValuation(null)
    if (!playerId) return
    api
      .get<{
        market_value: number
        estimated_potential: number
        development_trajectory: string
      }>(`/players/${playerId}/valuation`)
      .then(setValuation)
      .catch(() => setValuation(null))
  }, [playerId])

  async function addToScoutingList() {
    if (!player) return
    setActionBusy('scouting')
    setActionNotice('')
    setActionError('')
    try {
      await api.post(`/scouting/watchlist/${player.id}`, {})
      setActionNotice('Player added to My Scouts.')
    } catch (reason) {
      setActionError(reason instanceof Error ? reason.message : 'Unable to add player to My Scouts.')
    } finally {
      setActionBusy(null)
    }
  }

  function openDealModal(dealType: 'transfer' | 'loan') {
    setDealModal(dealType)
    setDealAmount('')
    setLoanMonths('6')
    setActionError('')
  }

  async function sendDeal(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!player || !dealModal) return
    const amountUsd = Number(dealAmount)
    if (!Number.isFinite(amountUsd) || amountUsd < 0) {
      setActionError('Enter a valid USD amount.')
      return
    }
    if (dealModal === 'loan') {
      const duration = Number(loanMonths)
      if (!Number.isInteger(duration) || duration < 1 || duration > 36) {
        setActionError('Enter a valid loan duration between 1 and 36 months.')
        return
      }
    }
    setActionBusy(dealModal === 'transfer' ? 'buy' : 'loan')
    setActionNotice('')
    setActionError('')
    try {
      await api.post('/organisations/mine/deals', {
        player_id: player.id,
        deal_type: dealModal,
        amount_usd: amountUsd,
        ...(dealModal === 'loan' ? { loan_months: Number(loanMonths) } : {}),
      })
      setActionNotice(dealModal === 'transfer' ? 'Transfer offer sent.' : 'Loan offer sent.')
      setDealModal(null)
    } catch (reason) {
      setActionError(reason instanceof Error ? reason.message : 'Unable to send player offer.')
    } finally {
      setActionBusy(null)
    }
  }

  const engines = player?.engine_report?.engines ?? {}
  const savedEngineRuns = player?.engine_runs ?? []
  const latestEngineRuns = new Map<string, EngineRun>()
  for (const run of savedEngineRuns) {
    if (!latestEngineRuns.has(run.engine)) latestEngineRuns.set(run.engine, run)
  }
  const displayedEngines = Object.entries(engines).map(
    ([name, value]) => [name, latestEngineRuns.get(name)?.output ?? value] as const,
  )
  const groupedEngineReports = engineDossierGroups
    .map((group) => ({
      ...group,
      reports: group.engines.flatMap((name) => {
        const report = displayedEngines.find(([engineName]) => engineName === name)
        return report ? [report] : []
      }),
    }))
    .filter((group) => group.reports.length > 0)
  const knownEngineNames = new Set<string>(engineDossierGroups.flatMap((group) => group.engines))
  const ungroupedReports = displayedEngines.filter(([name]) => !knownEngineNames.has(name))

  if (loading) {
    return (
      <div className="mx-auto max-w-[1440px] space-y-8 px-4 py-8 sm:px-6 lg:px-8">
        <div className="h-10 w-48 animate-pulse rounded-lg bg-white/[0.06]" />
        <div className="h-64 animate-pulse bg-white/[0.04]" />
        <div className="h-96 animate-pulse bg-white/[0.04]" />
      </div>
    )
  }

  if (error) {
    return (
      <section className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
        <div className="flex items-center gap-2 text-red-400">
          <AlertTriangle size={20} />
          <h2 className="font-semibold">Unable to load scouting dossier</h2>
        </div>
        <p className="mt-2 text-sm text-red-300/90">{error}</p>
        <Link
          to="/players"
          className="mt-4 inline-flex items-center gap-2 rounded-lg bg-white/10 px-3.5 py-2 text-xs font-semibold text-white hover:bg-white/15"
        >
          <ArrowLeft size={14} /> Return to player market
        </Link>
      </section>
    )
  }

  if (!player) {
    return (
      <section className="mx-auto max-w-3xl px-4 py-12 text-center text-slate-400">
        Player dossier not found.
      </section>
    )
  }

  const potential = asRecord(engines.potential)
  const lifecycle = asRecord(engines.player_lifecycle)
  const injury = asRecord(engines.injuries)
  const fitness = asRecord(engines.fitness)

  const attributes = player.attributes
  const bestAttributes = attributes
    ? Object.entries(attributes)
        .filter(([name]) => !name.startsWith('goalkeeping'))
        .sort((a, b) => b[1] - a[1])
        .slice(0, 3)
    : []

  const primaryPosition = player.positions.find((position) => position.is_primary)?.position ?? '—'
  const secondaryPositions = player.positions.filter((position) => !position.is_primary)

  const peakStatus = lifecycle.is_peak_age === true
  const retirementFlag = lifecycle.should_consider_retirement === true
  const injuryDays = Number(injury.current_days_remaining ?? 0)
  const isInjured = injuryDays > 0

  const potentialNumeric =
    typeof potential.estimated_potential === 'number'
      ? potential.estimated_potential
      : typeof valuation?.estimated_potential === 'number'
        ? valuation.estimated_potential
        : null

  const fitnessNumeric =
    typeof fitness.current_fitness === 'number' ? fitness.current_fitness : null

  return (
    <div className="mx-auto max-w-[1440px] space-y-10 px-4 pb-16 pt-3 text-slate-100 sm:px-6 lg:px-8">
      {/* Top Action Strip */}
      <nav
        aria-label="Dossier actions"
        className="sticky top-3 z-20 flex flex-col gap-3 border-b border-white/[0.1] bg-[#0B1215]/90 py-3 backdrop-blur-md md:flex-row md:items-center md:justify-between"
      >
        <Link
          to="/players"
          className="inline-flex w-fit items-center gap-2 rounded-lg px-2.5 py-1.5 text-sm font-semibold text-slate-300 transition-colors hover:bg-white/[0.06] hover:text-[#B7DD7A]"
        >
          <ArrowLeft size={16} />
          <span>Player Market</span>
        </Link>

        <div className="flex flex-wrap items-center gap-2">
          {/* {identity?.role && (
            <span className="hidden text-xs text-slate-500 xl:inline">
              {identity.role}
            </span>
          )} */}
          <button
            type="button"
            onClick={() => void addToScoutingList()}
            disabled={actionBusy === 'scouting'}
            className="rounded-lg border border-white/15 bg-white/[0.04] px-3 py-1.5 text-xs font-bold text-slate-200 transition hover:bg-white/[0.08] disabled:opacity-50"
          >
            {actionBusy === 'scouting' ? 'Adding…' : 'Add to Scouting'}
          </button>
          <button
            type="button"
            onClick={() => openDealModal('transfer')}
            disabled={actionBusy === 'buy'}
            className="rounded-lg bg-[#B7DD7A] px-3 py-1.5 text-xs font-bold text-[#172019] transition hover:opacity-95 disabled:opacity-50"
          >
            {actionBusy === 'buy' ? 'Sending…' : 'Buy Player'}
          </button>
          <button
            type="button"
            onClick={() => openDealModal('loan')}
            disabled={actionBusy === 'loan'}
            className="rounded-lg border border-[#B7DD7A]/35 px-3 py-1.5 text-xs font-bold text-[#D6EBC0] transition hover:bg-[#B7DD7A]/10 disabled:opacity-50"
          >
            {actionBusy === 'loan' ? 'Sending…' : 'Request Loan'}
          </button>
          <span className="ml-1 font-mono text-[11px] font-bold uppercase tracking-[0.14em] text-slate-400">
            EQ-{String(player.id).padStart(4, '0')}
          </span>
        </div>
      </nav>

      {(actionNotice || actionError) && (
        <MessageNotice message={actionError || actionNotice || ''} tone={actionError ? 'error' : 'success'} />
      )}

      {/* Section 1: Player Header & Overview */}
      <section aria-labelledby="player-overview-heading" className="space-y-8 border-b border-white/[0.1] pb-10">
        <div className="grid gap-8 lg:grid-cols-[260px_minmax(0,1fr)] xl:grid-cols-[300px_minmax(0,1fr)]">
          <div className="space-y-3">
            <div className="relative aspect-[4/5] w-full max-w-[320px] overflow-hidden rounded-2xl bg-[#131F21]">
              <PlayerPortrait
                key={player.id}
                playerId={player.id}
                firstName={player.first_name}
                lastName={player.last_name}
                className="h-full w-full object-cover object-top"
              />
            </div>
            <div className="flex items-center justify-between text-[11px] text-slate-400">
              <span className="inline-flex items-center gap-1.5">
                <Sparkles size={12} className="text-[#B7DD7A]" />
                AI Synthetic Kit
              </span>
              <span className="font-mono font-bold text-[#B7DD7A]">
                OVR {player.current_ability}
              </span>
            </div>
          </div>

          <div className="min-w-0 space-y-6">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-md bg-[#B7DD7A] px-2.5 py-1 text-xs font-extrabold uppercase tracking-[0.12em] text-[#111913]">
                {primaryPosition}
              </span>
              <span className="rounded-md bg-white/[0.06] px-2.5 py-1 text-xs font-semibold text-slate-200">
                {player.nationality}
              </span>
              <span className="rounded-md bg-white/[0.06] px-2.5 py-1 text-xs font-medium text-slate-300">
                {player.age} yrs · {player.preferred_foot} foot
              </span>
              {peakStatus && (
                <span className="inline-flex items-center gap-1 rounded-md bg-amber-400/15 px-2.5 py-1 text-xs font-semibold text-amber-200">
                  <TrendingUp size={12} /> Peak Window
                </span>
              )}
              {retirementFlag && (
                <span className="rounded-md bg-white/[0.08] px-2.5 py-1 text-xs font-semibold text-slate-300">
                  Late Career
                </span>
              )}
            </div>

            <h1
              id="player-overview-heading"
              className="break-words font-display text-4xl font-extrabold tracking-tight text-white sm:text-5xl lg:text-6xl"
            >
              {player.first_name}{' '}
              <span className="text-slate-300">{player.last_name}</span>
            </h1>

            {/* Positions & Styles as Progress Bars */}
            {(secondaryPositions.length > 0 || player.styles.length > 0) && (
              <div className="grid gap-6 pt-2 sm:grid-cols-2">
                {secondaryPositions.length > 0 && (
                  <div className="space-y-3">
                    <h2 className="text-xs font-bold uppercase tracking-[0.14em] text-slate-400">
                      Secondary Positions
                    </h2>
                    <div className="divide-y divide-white/[0.06]">
                      {secondaryPositions.map((pos) => (
                        <div key={pos.position} className="space-y-1.5 py-2">
                          <div className="flex items-center justify-between text-xs">
                            <span className="font-medium text-slate-200">{pos.position}</span>
                            <span className="font-mono font-semibold text-slate-400">
                              {pos.familiarity}%
                            </span>
                          </div>
                          <ProgressBar value={pos.familiarity} max={100} heightClass="h-1.5" />
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {player.styles.length > 0 && (
                  <div className="space-y-3">
                    <h2 className="text-xs font-bold uppercase tracking-[0.14em] text-slate-400">
                      Tactical Styles
                    </h2>
                    <div className="divide-y divide-white/[0.06]">
                      {player.styles.map((style) => (
                        <div key={style.style} className="space-y-1.5 py-2">
                          <div className="flex items-center justify-between text-xs">
                            <span className="font-medium text-[#D6EBC0]">{style.style}</span>
                            <span className="font-mono font-bold text-[#B7DD7A]">
                              {style.suitability}%
                            </span>
                          </div>
                          <ProgressBar value={style.suitability} max={100} heightClass="h-1.5" />
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Key Metrics Row */}
            <div className="grid gap-6 border-t border-white/[0.08] pt-6 sm:grid-cols-2 xl:grid-cols-4">
              <KpiMetric
                label="Current Ability"
                value={String(player.current_ability)}
                note="Scouting grade"
                progressValue={player.current_ability}
                accent
                icon={Award}
              />
              <KpiMetric
                label="Potential Ceiling"
                value={
                  potentialNumeric !== null
                    ? displayNumber(potentialNumeric)
                    : displayNumber(potential.estimated_potential)
                }
                note="Projected peak"
                progressValue={potentialNumeric}
                icon={TrendingUp}
              />
              <KpiMetric
                label="Market Value"
                value={
                  valuation?.market_value
                    ? formatUsdAmount(valuation.market_value, currency)
                    : 'Calculating'
                }
                note={valuation?.development_trajectory ?? 'Valuation model'}
                icon={Sparkles}
              />
              <KpiMetric
                label="Fitness"
                value={displayNumber(fitness.current_fitness)}
                note="Match readiness"
                progressValue={fitnessNumeric}
                icon={Activity}
              />
            </div>
          </div>
        </div>
      </section>

      {/* Section 2: Attribute Profile */}
      <section aria-labelledby="attributes-heading" className="space-y-6 border-b border-white/[0.1] pb-10">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
          <div>
            <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#B7DD7A]">
              Technical Report
            </p>
            <h2
              id="attributes-heading"
              className="mt-1 font-display text-2xl font-bold text-white sm:text-3xl"
            >
              Attribute Profile
            </h2>
          </div>
          <div className="flex flex-wrap items-center gap-4 text-xs text-slate-400">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-full bg-[#A8D76F]" /> 75+ Elite
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-full bg-amber-300" /> 60–74 Solid
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-full bg-slate-500" /> &lt;60 Dev
            </span>
          </div>
        </div>

        {attributes ? (
          <div className="grid gap-8 md:grid-cols-2 xl:grid-cols-3">
            {attributeGroups
              .filter((group) => group.label !== 'Goalkeeping' || primaryPosition === 'GK')
              .map((group) => {
                const GroupIcon = group.icon
                return (
                  <div key={group.label} className="min-w-0 space-y-2 border-t border-white/[0.08] pt-4">
                    <div className="flex items-center gap-2">
                      <GroupIcon size={15} className="shrink-0 text-[#B7DD7A]" />
                      <h3 className="font-display text-base font-bold text-white">{group.label}</h3>
                    </div>
                    <p className="text-xs text-slate-400">{group.subtitle}</p>
                    <div className="divide-y divide-white/[0.06]">
                      {group.keys.map((key) => (
                        <AttributeBar key={key} label={key} value={attributes[key]} />
                      ))}
                    </div>
                  </div>
                )
              })}
          </div>
        ) : (
          <p className="py-6 text-sm text-slate-400">
            Attribute data is not available for this player.
          </p>
        )}
      </section>

      {/* Section 3: Key Strengths & Availability */}
      <section
        aria-labelledby="availability-heading"
        className="grid gap-10 border-b border-white/[0.1] pb-10 lg:grid-cols-2"
      >
        <div className="min-w-0 space-y-4">
          <div className="flex items-center gap-2.5">
            <Sparkles size={18} className="shrink-0 text-[#B7DD7A]" />
            <div>
              <h2 className="font-display text-xl font-bold text-white">Key Strengths</h2>
              <p className="text-xs text-slate-400">Highest-rated outfield traits</p>
            </div>
          </div>

          {bestAttributes.length > 0 ? (
            <div className="divide-y divide-white/[0.06]">
              {bestAttributes.map(([name, value], index) => (
                <div key={name} className="space-y-2 py-3">
                  <div className="flex items-center justify-between gap-3">
                    <span className="min-w-0 truncate text-sm font-semibold text-slate-100">
                      {index + 1}. {formatLabel(name)}
                    </span>
                    <span className="shrink-0 font-mono text-sm font-extrabold tabular-nums text-[#B7DD7A]">
                      {value}
                    </span>
                  </div>
                  <ProgressBar value={value} max={100} heightClass="h-2" />
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500">No attribute ratings recorded.</p>
          )}
        </div>

        <div className="min-w-0 space-y-4">
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <UserCheck size={18} className="shrink-0 text-emerald-400" />
              <div>
                <h2 id="availability-heading" className="font-display text-xl font-bold text-white">
                  Availability
                </h2>
                <p className="text-xs text-slate-400">Fitness &amp; medical status</p>
              </div>
            </div>
            <span
              className={`shrink-0 rounded-full px-3 py-1 text-xs font-bold ${
                isInjured
                  ? 'bg-amber-500/15 text-amber-300'
                  : 'bg-emerald-500/15 text-emerald-300'
              }`}
            >
              {isInjured ? 'In Recovery' : 'Match Fit'}
            </span>
          </div>

          <div className="grid gap-6 sm:grid-cols-2">
            <div className="space-y-2">
              <p className="text-[11px] font-bold uppercase tracking-[0.14em] text-slate-400">
                Condition
              </p>
              <p className="font-display text-2xl font-bold tabular-nums text-white">
                {displayNumber(fitness.current_fitness)}
              </p>
              <ProgressBar value={fitnessNumeric ?? 0} max={100} heightClass="h-2" />
            </div>

            <div className="space-y-2">
              <p className="text-[11px] font-bold uppercase tracking-[0.14em] text-slate-400">
                Injury Days Remaining
              </p>
              <p className="font-display text-2xl font-bold tabular-nums text-white">
                {injuryDays}
              </p>
              <ProgressBar
                value={Math.max(0, 30 - Math.min(30, injuryDays))}
                max={30}
                heightClass="h-2"
              />
            </div>
          </div>
        </div>
      </section>

      {/* Section 4: Engine Dossier Reports */}
      {(groupedEngineReports.length > 0 || ungroupedReports.length > 0) && (
        <section aria-labelledby="engine-reports-heading" className="space-y-8">
          <div className="flex items-center gap-2.5">
            <Cpu size={18} className="shrink-0 text-[#B7DD7A]" />
            <div>
              <h2
                id="engine-reports-heading"
                className="font-display text-xl font-bold text-white sm:text-2xl"
              >
                Engine Dossier
              </h2>
              <p className="text-xs text-slate-400">
                Simulation engine outputs and projections
              </p>
            </div>
          </div>

          <div className="space-y-10">
            {groupedEngineReports.map((group) => (
              <div key={group.title} className="space-y-4 border-t border-white/[0.08] pt-6">
                <div>
                  <h3 className="font-display text-lg font-bold text-white">{group.title}</h3>
                  <p className="text-xs text-slate-400">{group.detail}</p>
                </div>

                <div className="grid gap-8 md:grid-cols-2">
                  {group.reports.map(([engineName, engineOutput]) => (
                    <div key={engineName} className="min-w-0 space-y-2">
                      <h4 className="text-xs font-bold uppercase tracking-[0.14em] text-[#B7DD7A]">
                        {formatLabel(engineName)}
                      </h4>
                      <EngineMetricList value={engineOutput} currency={currency} />
                    </div>
                  ))}
                </div>
              </div>
            ))}

            {ungroupedReports.length > 0 && (
              <div className="space-y-4 border-t border-white/[0.08] pt-6">
                <h3 className="font-display text-lg font-bold text-white">Other Engines</h3>
                <div className="grid gap-8 md:grid-cols-2">
                  {ungroupedReports.map(([engineName, engineOutput]) => (
                    <div key={engineName} className="min-w-0 space-y-2">
                      <h4 className="text-xs font-bold uppercase tracking-[0.14em] text-[#B7DD7A]">
                        {formatLabel(engineName)}
                      </h4>
                      <EngineMetricList value={engineOutput} currency={currency} />
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </section>
      )}

      {/* Deal Modal */}
      {dealModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm"
          role="dialog"
          aria-modal="true"
          aria-label={dealModal === 'transfer' ? 'Buy player offer' : 'Request loan offer'}
        >
          <form
            onSubmit={(event) => void sendDeal(event)}
            className="w-full max-w-md space-y-4 rounded-2xl border border-white/15 bg-[#0E1619] p-6 text-slate-100 shadow-2xl"
          >
            <h2 className="font-display text-lg font-bold text-white">
              {dealModal === 'transfer' ? 'Transfer Offer' : 'Loan Offer'} — {player.first_name}{' '}
              {player.last_name}
            </h2>

            <div className="space-y-1.5">
              <label htmlFor="deal-amount-usd" className="block text-xs font-semibold text-slate-300">
                Offer Amount (USD)
              </label>
              <input
                id="deal-amount-usd"
                type="number"
                min={0}
                step="any"
                required
                value={dealAmount}
                onChange={(event) => setDealAmount(event.target.value)}
                className="w-full rounded-lg border border-white/15 bg-black/40 px-3 py-2 text-sm text-white focus:border-[#B7DD7A] focus:outline-none"
                placeholder="e.g. 250000"
              />
            </div>

            {dealModal === 'loan' && (
              <div className="space-y-1.5">
                <label htmlFor="loan-months" className="block text-xs font-semibold text-slate-300">
                  Duration (Months, 1–36)
                </label>
                <input
                  id="loan-months"
                  type="number"
                  min={1}
                  max={36}
                  required
                  value={loanMonths}
                  onChange={(event) => setLoanMonths(event.target.value)}
                  className="w-full rounded-lg border border-white/15 bg-black/40 px-3 py-2 text-sm text-white focus:border-[#B7DD7A] focus:outline-none"
                />
              </div>
            )}

            <div className="flex items-center justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setDealModal(null)}
                className="rounded-lg border border-white/15 px-3.5 py-2 text-xs font-semibold text-slate-300 hover:bg-white/[0.06]"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={actionBusy === 'buy' || actionBusy === 'loan'}
                className="rounded-lg bg-[#B7DD7A] px-4 py-2 text-xs font-bold text-[#172019] disabled:opacity-50"
              >
                {actionBusy === 'buy' || actionBusy === 'loan' ? 'Sending…' : 'Send Offer'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}
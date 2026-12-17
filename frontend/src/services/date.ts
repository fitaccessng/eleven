export function toLocalDateTimeInput(date: Date): string {
  const pad = (value: number) => String(value).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}

export function addLocalDays(date: Date, days: number): Date {
  const next = new Date(date)
  next.setDate(next.getDate() + days)
  return next
}

export function formatScoutingDate(value: string | Date): { weekday: string; date: string; time: string } {
  const date = value instanceof Date ? value : new Date(value)
  return {
    weekday: new Intl.DateTimeFormat(undefined, { weekday: 'short' }).format(date),
    date: new Intl.DateTimeFormat(undefined, { day: '2-digit', month: 'short', year: 'numeric' }).format(date),
    time: new Intl.DateTimeFormat(undefined, { hour: '2-digit', minute: '2-digit' }).format(date),
  }
}

export function formatScoutingDuration(startsAt: string, endsAt: string): string {
  const start = new Date(startsAt)
  const end = new Date(endsAt)
  const hours = Math.max(0, Math.round((end.getTime() - start.getTime()) / 36e5 * 10) / 10)
  if (hours < 24) return `${hours}h window`
  const days = Math.round(hours / 24 * 10) / 10
  return `${days} day${days === 1 ? '' : 's'} window`
}

export function getLocalTimezoneLabel(): string {
  return Intl.DateTimeFormat().resolvedOptions().timeZone || 'Local time'
}

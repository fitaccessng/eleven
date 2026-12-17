export interface Organisation {
  id: number
  name: string
  reputation: number
  level: number
  scout_credits: number
}

export interface HealthStatus {
  status: 'ok' | 'error'
  app: string
}

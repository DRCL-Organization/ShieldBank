export type AccountKind = 'current' | 'savings' | 'investment'
export type TransactionKind = 'transfer' | 'deposit' | 'withdrawal'

export interface Transaction {
  id: number
  kind: TransactionKind
  direction: 'in' | 'out'
  amount: string
  counterparty_iban: string | null
  description: string
  created_at: string
}

export interface Account {
  id: number
  iban: string
  kind: AccountKind
  currency: string
  balance: string
  recent_transactions: Transaction[]
}

export interface Me {
  id: number
  first_name: string
  last_name: string
  email: string
  is_staff: boolean
  accounts: Account[]
}

export interface AuditEntry {
  id: number
  created_at: string
  ip: string
  email: string | null
  method: string
  path: string
  status_code: number
  latency_ms: number
  blocked: boolean
}

export interface Page<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

export interface TransferRequest {
  from_account: number
  to_iban: string
  amount: string
  description: string
}

export interface BenchmarkRun {
  workers: number
  seconds: number
  speedup: number
  efficiency: number
}

export interface Benchmark {
  machine: string
  measured_at: string
  simulations: number
  horizon_days: number
  runs: BenchmarkRun[]
}

export interface RiskResult {
  portfolio_value: number
  horizon_days: number
  simulations: number
  var_95: number
  var_99: number
  cvar_99: number
  seconds: number
  workers: number
  loss_histogram: { bin_edges: number[]; counts: number[] }
  benchmark: Benchmark | null
}

export interface ScoreReason {
  feature: string
  label: string
  value: number
  effect: 'positive' | 'negative'
}

export interface CreditScore {
  score: number
  eligible: boolean
  model: string
  detail?: string
  reasons: ScoreReason[]
}

export type AccountKind = 'current' | 'savings' | 'investment' | 'credit'
export type TransactionKind =
  'transfer' | 'deposit' | 'withdrawal' | 'card_payment' | 'loan_disbursement' | 'loan_payment'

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
  credit_limit: string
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

export type CardNetwork = 'visa' | 'mastercard'
export type CardStatus = 'active' | 'frozen'

export interface Card {
  id: number
  account: number
  account_kind: AccountKind
  account_iban: string
  network: CardNetwork
  last4: string
  holder_name: string
  expiry_month: number
  expiry_year: number
  status: CardStatus
  created_at: string
}

export interface CardDetails {
  number: string
  cvv: string
  expiry_month: number
  expiry_year: number
  holder_name: string
}

export interface CardPaymentRequest {
  merchant: string
  amount: string
}

export interface Beneficiary {
  id: number
  name: string
  iban: string
  created_at: string
}

export interface SentTransfer {
  id: number
  from_account: number
  to_iban: string
  amount: string
  currency: string
  description: string
  created_at: string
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

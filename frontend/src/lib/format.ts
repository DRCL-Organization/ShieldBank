import type { AccountKind, Transaction, TransactionKind } from '../api/types'

const MINUS = '−'
const integerFormat = new Intl.NumberFormat('ro-RO')
const timeFormat = new Intl.DateTimeFormat('ro-RO', { hour: '2-digit', minute: '2-digit' })
const dayFormat = new Intl.DateTimeFormat('ro-RO', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
})
const dayWithYearFormat = new Intl.DateTimeFormat('ro-RO', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  year: 'numeric',
})
const logTimeFormat = new Intl.DateTimeFormat('ro-RO', {
  day: 'numeric',
  month: 'short',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
})
const dateFormat = new Intl.DateTimeFormat('ro-RO', {
  day: 'numeric',
  month: 'long',
  year: 'numeric',
})

export function toCents(amount: string): bigint {
  const negative = amount.startsWith('-')
  const [whole, fraction = ''] = amount.replace('-', '').split('.')
  const cents = BigInt(whole) * 100n + BigInt(fraction.padEnd(2, '0').slice(0, 2))
  return negative ? -cents : cents
}

export function splitCents(cents: bigint): { whole: string; fraction: string } {
  const absolute = cents < 0n ? -cents : cents
  const whole = integerFormat.format(absolute / 100n)
  const fraction = String(absolute % 100n).padStart(2, '0')
  return { whole: cents < 0n ? `${MINUS}${whole}` : whole, fraction: `,${fraction}` }
}

export function formatCents(cents: bigint): string {
  const { whole, fraction } = splitCents(cents)
  return whole + fraction
}

export function formatMoney(amount: string, currency: string): string {
  return `${formatCents(toCents(amount))} ${currency}`
}

export function formatSignedAmount(transaction: Transaction): string {
  const sign = transaction.direction === 'in' ? '+' : MINUS
  return sign + formatCents(toCents(transaction.amount))
}

export function formatLei(value: number, fractionDigits = 0): string {
  const formatted = new Intl.NumberFormat('ro-RO', {
    minimumFractionDigits: fractionDigits,
    maximumFractionDigits: fractionDigits,
  }).format(Math.abs(value))
  return `${value < 0 ? MINUS : ''}${formatted} RON`
}

export function formatDecimal(value: number, fractionDigits: number): string {
  const formatted = new Intl.NumberFormat('ro-RO', {
    minimumFractionDigits: fractionDigits,
    maximumFractionDigits: fractionDigits,
  }).format(Math.abs(value))
  return value < 0 ? MINUS + formatted : formatted
}

export function formatPercent(ratio: number): string {
  return new Intl.NumberFormat('ro-RO', { style: 'percent', maximumFractionDigits: 0 }).format(
    ratio,
  )
}

// Turns what the user typed into the form the API reads. "6.000,50" -> "6000.50".
// The server still decides whether the amount is valid.
export function typedAmountToApi(typed: string): string {
  const compact = typed.replace(/\s/g, '')
  if (compact.includes(',')) {
    return compact.replace(/\./g, '').replace(',', '.')
  }
  return compact
}

export function typedAmountToCents(typed: string): bigint | null {
  const apiAmount = typedAmountToApi(typed)
  if (!/^\d+(\.\d{1,2})?$/.test(apiAmount)) {
    return null
  }
  return toCents(apiAmount)
}

export function groupIban(iban: string): string {
  return iban
    .replace(/\s/g, '')
    .toUpperCase()
    .replace(/(.{4})(?=.)/g, '$1 ')
}

export function shortIban(iban: string): string {
  return `•• ${iban.slice(-4)}`
}

function needsDe(count: number): boolean {
  const lastTwo = count % 100
  return count !== 0 && (lastTwo === 0 || lastTwo >= 20)
}

export function plural(count: number, one: string, many: string): string {
  if (count === 1) {
    return `1 ${one}`
  }
  const number = integerFormat.format(count)
  return needsDe(count) ? `${number} de ${many}` : `${number} ${many}`
}

function capitalize(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1)
}

function localDayKey(date: Date): string {
  return `${date.getFullYear()}-${date.getMonth()}-${date.getDate()}`
}

export function dayLabel(date: Date, now: Date = new Date()): string {
  const yesterday = new Date(now)
  yesterday.setDate(now.getDate() - 1)
  if (localDayKey(date) === localDayKey(now)) {
    return 'Azi'
  }
  if (localDayKey(date) === localDayKey(yesterday)) {
    return 'Ieri'
  }
  const format = date.getFullYear() === now.getFullYear() ? dayFormat : dayWithYearFormat
  return capitalize(format.format(date))
}

export function formatTime(iso: string): string {
  return timeFormat.format(new Date(iso))
}

export function formatDateTime(iso: string): string {
  const date = new Date(iso)
  return `${dateFormat.format(date)}, ${timeFormat.format(date)}`
}

export function formatLogTime(iso: string): string {
  return logTimeFormat.format(new Date(iso))
}

export interface DayGroup {
  key: string
  label: string
  transactions: Transaction[]
}

export function groupByDay(transactions: Transaction[], now: Date = new Date()): DayGroup[] {
  const groups: DayGroup[] = []
  for (const transaction of transactions) {
    const date = new Date(transaction.created_at)
    const key = localDayKey(date)
    const last = groups.at(-1)
    if (last?.key === key) {
      last.transactions.push(transaction)
    } else {
      groups.push({ key, label: dayLabel(date, now), transactions: [transaction] })
    }
  }
  return groups
}

const ACCOUNT_KIND_LABELS: Record<AccountKind, string> = {
  current: 'Cont curent',
  savings: 'Economii',
  investment: 'Investiții',
  credit: 'Card de credit',
}

const TRANSACTION_KIND_LABELS: Record<TransactionKind, string> = {
  transfer: 'Transfer',
  deposit: 'Depunere',
  withdrawal: 'Retragere',
  card_payment: 'Plată cu cardul',
  loan_disbursement: 'Credit primit',
  loan_payment: 'Rată credit',
}

export function accountKindLabel(kind: AccountKind): string {
  return ACCOUNT_KIND_LABELS[kind]
}

export function transactionKindLabel(kind: TransactionKind): string {
  return TRANSACTION_KIND_LABELS[kind]
}

export function transactionTitle(transaction: Transaction): string {
  return transaction.description || transactionKindLabel(transaction.kind)
}

export function counterpartyLabel(transaction: Transaction): string {
  if (transaction.counterparty_iban) {
    return shortIban(transaction.counterparty_iban)
  }
  return transactionKindLabel(transaction.kind)
}

export function groupCardNumber(number: string): string {
  return number.replace(/(\d{4})(?=\d)/g, '$1 ')
}

export function maskedCardNumber(last4: string): string {
  return `•••• •••• •••• ${last4}`
}

export function formatExpiry(month: number, year: number): string {
  return `${String(month).padStart(2, '0')}/${String(year % 100).padStart(2, '0')}`
}

export function compactIban(iban: string): string {
  return iban.replace(/\s/g, '').toUpperCase()
}

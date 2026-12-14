import type { Account } from '../api/types'
import { formatCents, splitCents, toCents } from '../lib/format'
import { ButtonLink } from './Button'

function totalsByCurrency(accounts: Account[]): [string, bigint][] {
  const totals = new Map<string, bigint>()
  for (const account of accounts) {
    totals.set(account.currency, (totals.get(account.currency) ?? 0n) + toCents(account.balance))
  }
  return [...totals]
}

interface BalancePanelProps {
  accounts: Account[]
  transferHref: string
}

export function BalancePanel({ accounts, transferHref }: BalancePanelProps) {
  const ownMoney = accounts.filter((account) => account.kind !== 'credit')
  const totals = totalsByCurrency(ownMoney)
  const [[currency, cents], ...otherTotals] =
    totals.length > 0 ? totals : [[accounts[0].currency, 0n] as [string, bigint]]
  const { whole, fraction } = splitCents(cents)

  return (
    <section
      aria-labelledby="total-balance"
      className="on-dark flex flex-col gap-6 rounded-panel bg-primary px-6 py-7 text-surface md:flex-row md:items-end md:justify-between md:px-8 md:py-9"
    >
      <div>
        <h2 id="total-balance" className="text-label text-line">
          Sold total
        </h2>
        <p className="mt-2 font-semibold">
          <span className="text-display-sm md:text-display">{whole}</span>
          <span className="text-heading text-muted">
            {fraction} {currency}
          </span>
        </p>
        {otherTotals.map(([otherCurrency, otherCents]) => (
          <p key={otherCurrency} className="mt-1 text-title text-line">
            {formatCents(otherCents)} {otherCurrency}
          </p>
        ))}
      </div>
      <ButtonLink variant="inverse" to={transferHref} className="h-12 w-full md:w-auto">
        Transfer nou
      </ButtonLink>
    </section>
  )
}

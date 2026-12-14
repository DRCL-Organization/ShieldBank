import type { Account } from '../api/types'
import { accountKindLabel, formatCents, shortIban, toCents } from '../lib/format'

interface AccountStripProps {
  accounts: Account[]
  selectedId: number
  onSelect: (accountId: number) => void
}

export function AccountStrip({ accounts, selectedId, onSelect }: AccountStripProps) {
  return (
    <div
      role="group"
      aria-label="Alege contul"
      className="flex flex-col overflow-hidden rounded-panel border border-line bg-surface md:flex-row"
    >
      {accounts.map((account) => {
        const selected = account.id === selectedId
        return (
          <button
            key={account.id}
            type="button"
            aria-pressed={selected}
            onClick={() => onSelect(account.id)}
            className={`relative flex flex-1 focus-visible:-outline-offset-4 items-center justify-between gap-4 border-line px-4 py-4 text-left transition-colors duration-200 not-first:border-t md:flex-col md:items-start md:gap-3 md:px-6 md:py-5 md:not-first:border-t-0 md:not-first:border-l ${
              selected
                ? 'after:absolute after:inset-x-0 after:bottom-0 after:h-0.5 after:bg-primary'
                : 'text-muted hover:text-primary'
            }`}
          >
            <span className="flex flex-col">
              <span className="text-label font-semibold">{accountKindLabel(account.kind)}</span>
              <span className="font-mono text-label text-muted">{shortIban(account.iban)}</span>
            </span>
            <span className="font-semibold">
              <span className={`text-title md:text-heading ${selected ? 'text-primary' : ''}`}>
                {formatCents(toCents(account.balance))}
              </span>{' '}
              <span className="text-label text-muted">{account.currency}</span>
            </span>
          </button>
        )
      })}
    </div>
  )
}

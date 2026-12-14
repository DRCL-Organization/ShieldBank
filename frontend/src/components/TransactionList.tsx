import type { Transaction } from '../api/types'
import {
  counterpartyLabel,
  formatSignedAmount,
  formatTime,
  groupByDay,
  transactionTitle,
} from '../lib/format'

interface TransactionListProps {
  transactions: Transaction[]
  onSelect: (transaction: Transaction) => void
}

export function TransactionList({ transactions, onSelect }: TransactionListProps) {
  return (
    <div className="flex flex-col">
      {groupByDay(transactions).map((group) => (
        <section key={group.key} aria-label={group.label}>
          <h3 className="border-b border-line px-4 pt-5 pb-2 text-label font-semibold md:px-6">
            {group.label}
          </h3>
          <ul>
            {group.transactions.map((transaction) => (
              <li key={transaction.id}>
                <TransactionRow transaction={transaction} onSelect={onSelect} />
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  )
}

function TransactionRow({
  transaction,
  onSelect,
}: {
  transaction: Transaction
  onSelect: (transaction: Transaction) => void
}) {
  const time = formatTime(transaction.created_at)
  const counterparty = counterpartyLabel(transaction)
  const incoming = transaction.direction === 'in'

  return (
    <button
      type="button"
      onClick={() => onSelect(transaction)}
      className="grid w-full grid-cols-[minmax(0,1fr)_auto] focus-visible:-outline-offset-4 items-center gap-x-4 border-b border-line px-4 py-3 text-left transition-colors duration-200 hover:bg-canvas md:h-12 md:grid-cols-[3.5rem_minmax(0,1fr)_minmax(0,13rem)_9rem] md:px-6 md:py-0"
    >
      <span className="hidden text-label text-muted md:block">{time}</span>
      <span className="truncate">{transactionTitle(transaction)}</span>
      <span
        className={`hidden truncate text-label text-muted md:block ${transaction.counterparty_iban ? 'font-mono' : ''}`}
      >
        {counterparty}
      </span>
      <span className={`text-right font-semibold ${incoming ? 'text-good' : ''}`}>
        {formatSignedAmount(transaction)}
      </span>
      <span className="col-span-2 truncate text-label text-muted md:hidden">
        {time} · {counterparty}
      </span>
    </button>
  )
}

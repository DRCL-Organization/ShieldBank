import { useBeneficiaries, useRecentTransfers } from '../api/queries'
import type { Account, SentTransfer } from '../api/types'
import { accountKindLabel, dayLabel, formatMoney, shortIban } from '../lib/format'
import { Button } from './Button'
import { ErrorState, LoadingRows } from './States'

interface SentTransferRowProps {
  transfer: SentTransfer
  recipient: string
  onRepeat: (transfer: SentTransfer) => void
}

export function SentTransferRow({ transfer, recipient, onRepeat }: SentTransferRowProps) {
  const amount = formatMoney(transfer.amount, transfer.currency)
  const when = dayLabel(new Date(transfer.created_at))

  return (
    <li className="flex items-center justify-between gap-3 border-b border-line py-3 last:border-b-0">
      <div className="min-w-0">
        <p className="truncate font-semibold">{recipient}</p>
        <p className="truncate text-label text-muted">
          {transfer.description ? `${when} · ${transfer.description}` : when}
        </p>
      </div>
      <div className="flex shrink-0 items-center gap-4">
        <span className="font-semibold tabular-nums">{amount}</span>
        <Button
          variant="quiet"
          className="text-label"
          aria-label={`Repetă plata de ${amount} către ${recipient}`}
          onClick={() => onRepeat(transfer)}
        >
          Repetă
        </Button>
      </div>
    </li>
  )
}

interface RecentTransfersProps {
  accounts: Account[]
  onRepeat: (transfer: SentTransfer) => void
}

export function RecentTransfers({ accounts, onRepeat }: RecentTransfersProps) {
  const recent = useRecentTransfers()
  const beneficiaries = useBeneficiaries()

  function recipientOf(iban: string): string {
    const own = accounts.find((account) => account.iban === iban)
    if (own) {
      return accountKindLabel(own.kind)
    }
    const saved = beneficiaries.data?.find((beneficiary) => beneficiary.iban === iban)
    return saved ? saved.name : shortIban(iban)
  }

  return (
    <section
      aria-labelledby="recent-transfers"
      className="rounded-panel border border-line bg-surface p-5 md:p-6"
    >
      <h2 id="recent-transfers" className="text-title font-semibold">
        Plăți recente
      </h2>
      {recent.isPending && <LoadingRows rows={3} />}
      {recent.isError && <ErrorState error={recent.error} onRetry={() => recent.refetch()} />}
      {recent.data && recent.data.length === 0 && (
        <p className="mt-2 text-label text-muted">Nu ai trimis încă bani.</p>
      )}
      {recent.data && recent.data.length > 0 && (
        <ul className="mt-2 flex flex-col">
          {recent.data.map((transfer) => (
            <SentTransferRow
              key={transfer.id}
              transfer={transfer}
              recipient={recipientOf(transfer.to_iban)}
              onRepeat={onRepeat}
            />
          ))}
        </ul>
      )}
    </section>
  )
}

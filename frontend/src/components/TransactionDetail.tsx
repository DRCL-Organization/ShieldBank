import type { Account, Transaction } from '../api/types'
import {
  accountKindLabel,
  formatDateTime,
  formatSignedAmount,
  groupIban,
  shortIban,
  transactionKindLabel,
} from '../lib/format'
import { ButtonLink } from './Button'
import { DetailRow, DetailSheet } from './DetailSheet'

interface TransactionDetailProps {
  transaction: Transaction | null
  account: Account
  onClose: () => void
}

function repeatHref(transaction: Transaction, account: Account, toIban: string): string {
  const params = new URLSearchParams({
    din: String(account.id),
    catre: toIban,
    suma: transaction.amount,
    descriere: transaction.description,
  })
  return `/transfer?${params}`
}

export function TransactionDetail({ transaction, account, onClose }: TransactionDetailProps) {
  return (
    <DetailSheet item={transaction} title="Detalii tranzacție" onClose={onClose}>
      {(shown) => (
        <>
          <div>
            <p
              className={`text-heading font-semibold ${shown.direction === 'in' ? 'text-good' : ''}`}
            >
              {formatSignedAmount(shown)} {account.currency}
            </p>
            <p className="mt-1 text-label text-muted">{formatDateTime(shown.created_at)}</p>
          </div>

          <dl className="flex flex-col">
            <DetailRow label="Tip">{transactionKindLabel(shown.kind)}</DetailRow>
            <DetailRow label={shown.direction === 'out' ? 'Din contul' : 'În contul'}>
              {accountKindLabel(account.kind)}{' '}
              <span className="font-mono text-muted">{shortIban(account.iban)}</span>
            </DetailRow>
            {shown.counterparty_iban && (
              <DetailRow label={shown.direction === 'out' ? 'Către' : 'De la'}>
                <span className="font-mono text-label">{groupIban(shown.counterparty_iban)}</span>
              </DetailRow>
            )}
            {shown.description && <DetailRow label="Descriere">{shown.description}</DetailRow>}
            <DetailRow label="Nr. tranzacție">
              <span className="font-mono">{shown.id}</span>
            </DetailRow>
            <DetailRow label="Stare">Finalizată</DetailRow>
          </dl>

          {shown.kind === 'transfer' &&
            shown.direction === 'out' &&
            shown.counterparty_iban &&
            account.kind !== 'credit' && (
              <ButtonLink
                variant="secondary"
                to={repeatHref(shown, account, shown.counterparty_iban)}
                className="self-start"
              >
                Repetă tranzacția
              </ButtonLink>
            )}
        </>
      )}
    </DetailSheet>
  )
}

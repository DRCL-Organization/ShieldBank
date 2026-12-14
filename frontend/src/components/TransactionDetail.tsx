import { useEffect, useId, useRef, useState, type ReactNode } from 'react'

import type { Account, Transaction } from '../api/types'
import {
  accountKindLabel,
  formatDateTime,
  formatSignedAmount,
  groupIban,
  shortIban,
  transactionKindLabel,
} from '../lib/format'

interface TransactionDetailProps {
  transaction: Transaction | null
  account: Account
  onClose: () => void
}

export function TransactionDetail({ transaction, account, onClose }: TransactionDetailProps) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const titleId = useId()
  const [shown, setShown] = useState(transaction)
  if (transaction !== null && transaction !== shown) {
    setShown(transaction)
  }

  useEffect(() => {
    const dialog = dialogRef.current
    if (dialog === null) {
      return
    }
    if (transaction !== null && !dialog.open) {
      dialog.showModal()
    }
    if (transaction === null && dialog.open) {
      dialog.close()
    }
  }, [transaction])

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={titleId}
      className="detail-sheet"
      onClose={onClose}
      onClick={(event) => {
        if (event.target === event.currentTarget) {
          event.currentTarget.close()
        }
      }}
    >
      {shown && (
        <div className="flex h-full flex-col gap-8 px-6 pt-6 pb-10">
          <div className="flex items-center justify-between">
            <h2 id={titleId} className="text-title font-semibold">
              Detalii tranzacție
            </h2>
            <button
              type="button"
              onClick={() => dialogRef.current?.close()}
              className="-mr-2 h-11 px-2 text-label font-semibold underline-offset-4 hover:underline"
            >
              Închide
            </button>
          </div>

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
        </div>
      )}
    </dialog>
  )
}

function DetailRow({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-6 border-b border-line py-3">
      <dt className="shrink-0 text-label text-muted">{label}</dt>
      <dd className="text-right break-words">{children}</dd>
    </div>
  )
}

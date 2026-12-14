import type { ReactNode } from 'react'

import type { Card, CardDetails } from '../api/types'
import { formatExpiry, groupCardNumber } from '../lib/format'
import { ShieldMark } from './ShieldMark'

const NETWORK_ON_CARD = { visa: 'VISA', mastercard: 'Mastercard' }

interface BankCardProps {
  card: Card
  details?: CardDetails | null
}

export function BankCard({ card, details = null }: BankCardProps) {
  const credit = card.account_kind === 'credit'
  const frozen = card.status === 'frozen'

  return (
    <div
      className={`flex aspect-card w-full max-w-card flex-col justify-between rounded-panel p-5 text-surface ${
        credit ? 'bg-primary' : 'bg-primary-hover'
      }`}
    >
      <div className="flex items-start justify-between gap-4">
        <span className="flex items-center gap-2 font-semibold">
          <ShieldMark className="size-5" />
          ShieldBank
        </span>
        <span
          className={`text-label ${frozen ? 'rounded-control border border-line px-2' : 'text-line'}`}
        >
          {frozen ? 'Blocat temporar' : credit ? 'Credit' : 'Debit'}
        </span>
      </div>

      <div aria-hidden="true" className="relative h-7 w-10 overflow-hidden rounded-control bg-line">
        <span className="absolute inset-x-0 top-1/2 h-px bg-muted" />
        <span className="absolute inset-y-0 left-1/2 w-px bg-muted" />
        <span className="absolute inset-x-2.5 inset-y-1.5 border border-muted" />
      </div>

      <div>
        <p className="font-mono text-title">
          {details ? (
            groupCardNumber(details.number)
          ) : (
            <>
              <span aria-hidden="true">•••• •••• •••• </span>
              <span className="sr-only">Cardul care se termină în </span>
              {card.last4}
            </>
          )}
        </p>
        <div className="mt-2 flex items-end justify-between gap-4 text-label">
          <div className="min-w-0">
            <p className="truncate">{card.holder_name}</p>
            <p className="flex gap-4">
              <span>
                <span className="text-line">Exp. </span>
                {formatExpiry(card.expiry_month, card.expiry_year)}
              </span>
              {details && (
                <span>
                  <span className="text-line">CVV </span>
                  <span className="font-mono">{details.cvv}</span>
                </span>
              )}
            </p>
          </div>
          <span className="shrink-0 text-body font-semibold">{NETWORK_ON_CARD[card.network]}</span>
        </div>
      </div>
    </div>
  )
}

export function CardPlaceholder({ children }: { children: ReactNode }) {
  return (
    <div className="flex aspect-card w-full max-w-card flex-col items-center justify-center gap-1 rounded-panel border border-dashed border-muted bg-surface p-6 text-center">
      {children}
    </div>
  )
}

import { useState, type FormEvent, type ReactNode } from 'react'
import { useSearchParams } from 'react-router'

import { ApiError } from '../api/client'
import { useMe, useTransfer } from '../api/queries'
import type { Account, Transaction } from '../api/types'
import { Button, ButtonLink } from '../components/Button'
import { Field, INPUT_CLASSES } from '../components/Field'
import { ErrorState, LoadingRows } from '../components/States'
import {
  accountKindLabel,
  formatCents,
  formatMoney,
  groupIban,
  shortIban,
  typedAmountToApi,
  typedAmountToCents,
} from '../lib/format'

export function TransferPage() {
  const me = useMe()

  return (
    <>
      <title>Transfer · ShieldBank</title>
      <h1 className="text-heading font-semibold">Transfer nou</h1>
      <div className="mt-6">
        {me.isPending && <LoadingRows rows={4} />}
        {me.isError && <ErrorState error={me.error} onRetry={() => me.refetch()} />}
        {me.data && me.data.accounts.length === 0 && (
          <p>Nu ai niciun cont din care să trimiți bani.</p>
        )}
        {me.data && me.data.accounts.length > 0 && <TransferForm accounts={me.data.accounts} />}
      </div>
    </>
  )
}

function accountOption(account: Account): string {
  return `${accountKindLabel(account.kind)} ${shortIban(account.iban)} · ${formatMoney(account.balance, account.currency)}`
}

function TransferForm({ accounts }: { accounts: Account[] }) {
  const [params] = useSearchParams()
  const preselected = accounts.find((account) => account.id === Number(params.get('din')))
  const [fromId, setFromId] = useState((preselected ?? accounts[0]).id)
  const [iban, setIban] = useState('')
  const [amount, setAmount] = useState('')
  const [description, setDescription] = useState('')
  const [confirming, setConfirming] = useState(false)
  const transfer = useTransfer()

  const source = accounts.find((account) => account.id === fromId) ?? accounts[0]
  const amountCents = typedAmountToCents(amount)
  const amountLabel = amountCents === null ? null : `${formatCents(amountCents)} ${source.currency}`
  const otherAccounts = accounts.filter((account) => account.id !== source.id)

  const error = transfer.error instanceof ApiError ? transfer.error : null
  const fieldErrors = error?.fieldErrors ?? {}
  const generalError = error && Object.keys(fieldErrors).length === 0 ? error.message : null

  function edited<T>(setter: (value: T) => void) {
    return (value: T) => {
      setter(value)
      setConfirming(false)
      if (transfer.isError) {
        transfer.reset()
      }
    }
  }
  const editFrom = edited(setFromId)
  const editIban = edited(setIban)
  const editAmount = edited(setAmount)
  const editDescription = edited(setDescription)

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!confirming) {
      setConfirming(true)
      return
    }
    transfer.mutate(
      {
        from_account: source.id,
        to_iban: iban,
        amount: typedAmountToApi(amount),
        description,
      },
      { onSettled: () => setConfirming(false) },
    )
  }

  function startOver() {
    setIban('')
    setAmount('')
    setDescription('')
    transfer.reset()
  }

  if (transfer.isSuccess) {
    return <TransferDone transaction={transfer.data} source={source} onStartOver={startOver} />
  }

  return (
    <div className="grid items-start gap-6 md:grid-cols-[minmax(0,1fr)_24rem]">
      <form
        noValidate
        onSubmit={submit}
        className="flex flex-col gap-5 rounded-panel border border-line bg-surface p-5 md:p-8"
      >
        <Field label="Din contul" errors={fieldErrors.from_account}>
          {({ id, describedBy, invalid }) => (
            <select
              id={id}
              value={source.id}
              onChange={(event) => editFrom(Number(event.target.value))}
              aria-describedby={describedBy}
              aria-invalid={invalid}
              className={INPUT_CLASSES}
            >
              {accounts.map((account) => (
                <option key={account.id} value={account.id}>
                  {accountOption(account)}
                </option>
              ))}
            </select>
          )}
        </Field>

        <Field
          label="IBAN destinatar"
          errors={fieldErrors.to_iban}
          hint={
            otherAccounts.length > 0 && (
              <span className="flex flex-wrap items-center gap-x-4 gap-y-0">
                <span>În alt cont al tău:</span>
                {otherAccounts.map((account) => (
                  <button
                    key={account.id}
                    type="button"
                    onClick={() => editIban(groupIban(account.iban))}
                    className="h-11 font-semibold text-primary underline-offset-4 hover:underline"
                  >
                    {accountKindLabel(account.kind)} {shortIban(account.iban)}
                  </button>
                ))}
              </span>
            )
          }
        >
          {({ id, describedBy, invalid }) => (
            <input
              id={id}
              value={iban}
              onChange={(event) => editIban(event.target.value)}
              onBlur={() => setIban(groupIban(iban))}
              placeholder="RO00 SHBK 0000 0000 0000 0000"
              autoComplete="off"
              autoCapitalize="characters"
              spellCheck={false}
              aria-describedby={describedBy}
              aria-invalid={invalid}
              className={`${INPUT_CLASSES} font-mono`}
            />
          )}
        </Field>

        <Field label="Suma" errors={fieldErrors.amount}>
          {({ id, describedBy, invalid }) => (
            <div className="relative">
              <input
                id={id}
                value={amount}
                onChange={(event) => editAmount(event.target.value)}
                inputMode="decimal"
                autoComplete="off"
                placeholder="0,00"
                aria-describedby={describedBy}
                aria-invalid={invalid}
                className={`${INPUT_CLASSES} pr-16 text-right`}
              />
              <span className="pointer-events-none absolute inset-y-0 right-3 flex items-center text-muted">
                {source.currency}
              </span>
            </div>
          )}
        </Field>

        <Field label="Descriere" errors={fieldErrors.description}>
          {({ id, describedBy, invalid }) => (
            <input
              id={id}
              value={description}
              onChange={(event) => editDescription(event.target.value)}
              placeholder="De exemplu: chirie decembrie"
              autoComplete="off"
              aria-describedby={describedBy}
              aria-invalid={invalid}
              className={INPUT_CLASSES}
            />
          )}
        </Field>

        <div aria-live="polite" className="flex flex-col gap-3 pt-2">
          {generalError && <p className="text-bad">{generalError}</p>}
          <Button type="submit" className="h-12 w-full" disabled={transfer.isPending}>
            {transfer.isPending
              ? 'Se trimite…'
              : confirming
                ? `Confirmă transferul${amountLabel ? ` de ${amountLabel}` : ''}`
                : 'Trimite banii'}
          </Button>
          {confirming && !transfer.isPending && (
            <Button variant="quiet" className="self-center" onClick={() => setConfirming(false)}>
              Anulează
            </Button>
          )}
        </div>
      </form>

      <aside
        aria-labelledby="transfer-summary"
        className="rounded-panel border border-line bg-surface p-5 md:p-6"
      >
        <h2 id="transfer-summary" className="text-title font-semibold">
          Verifică înainte să trimiți
        </h2>
        <dl className="mt-4 flex flex-col">
          <SummaryRow label="Din">
            {accountKindLabel(source.kind)}{' '}
            <span className="font-mono text-muted">{shortIban(source.iban)}</span>
          </SummaryRow>
          <SummaryRow label="Sold disponibil">
            {formatMoney(source.balance, source.currency)}
          </SummaryRow>
          <SummaryRow label="Către">
            {iban ? <span className="font-mono text-label">{groupIban(iban)}</span> : '—'}
          </SummaryRow>
          <SummaryRow label="Suma">
            <span className="font-semibold">{amountLabel ?? '—'}</span>
          </SummaryRow>
          {description && <SummaryRow label="Descriere">{description}</SummaryRow>}
        </dl>
      </aside>
    </div>
  )
}

function SummaryRow({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-4 border-b border-line py-3 last:border-b-0">
      <dt className="shrink-0 text-label text-muted">{label}</dt>
      <dd className="min-w-0 text-right break-words">{children}</dd>
    </div>
  )
}

interface TransferDoneProps {
  transaction: Transaction
  source: Account
  onStartOver: () => void
}

function TransferDone({ transaction, source, onStartOver }: TransferDoneProps) {
  return (
    <section
      aria-labelledby="transfer-done"
      className="max-w-panel rounded-panel border border-line bg-surface p-6 md:p-8"
    >
      <h2 id="transfer-done" className="text-title font-semibold" tabIndex={-1}>
        Transfer trimis
      </h2>
      <p className="mt-4 text-heading font-semibold">
        {formatMoney(transaction.amount, source.currency)}
      </p>
      {transaction.counterparty_iban && (
        <p className="mt-1 text-muted">
          către <span className="font-mono">{groupIban(transaction.counterparty_iban)}</span>
        </p>
      )}
      <p className="mt-6 border-t border-line pt-4">
        Sold nou în {accountKindLabel(source.kind)}:{' '}
        <span className="font-semibold">{formatMoney(source.balance, source.currency)}</span>
      </p>
      <div className="mt-8 flex flex-wrap gap-3">
        <Button onClick={onStartOver}>Fă alt transfer</Button>
        <ButtonLink variant="secondary" to={`/conturi?cont=${source.id}`}>
          Vezi în istoric
        </ButtonLink>
      </div>
    </section>
  )
}

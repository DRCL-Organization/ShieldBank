import { useRef, useState, type FormEvent, type ReactNode } from 'react'
import { useSearchParams } from 'react-router'

import { ApiError } from '../api/client'
import { useBeneficiaries, useMe, useSaveBeneficiary, useTransfer } from '../api/queries'
import type { Account, SentTransfer, Transaction } from '../api/types'
import { BeneficiaryList } from '../components/BeneficiaryList'
import { Button, ButtonLink } from '../components/Button'
import { Field, INPUT_CLASSES } from '../components/Field'
import { RecentTransfers } from '../components/RecentTransfers'
import { ErrorState, LoadingRows } from '../components/States'
import {
  accountKindLabel,
  compactIban,
  formatCents,
  formatMoney,
  groupIban,
  shortIban,
  toCents,
  typedAmountToApi,
  typedAmountToCents,
} from '../lib/format'

export function TransferPage() {
  const me = useMe()
  const sources = me.data?.accounts.filter((account) => account.kind !== 'credit') ?? []

  return (
    <>
      <title>Transfer · ShieldBank</title>
      <h1 className="text-heading font-semibold">Transfer nou</h1>
      <div className="mt-6">
        {me.isPending && <LoadingRows rows={4} />}
        {me.isError && <ErrorState error={me.error} onRetry={() => me.refetch()} />}
        {me.data && sources.length === 0 && <p>Nu ai niciun cont din care să trimiți bani.</p>}
        {me.data && sources.length > 0 && (
          <TransferForm accounts={me.data.accounts} sources={sources} />
        )}
      </div>
    </>
  )
}

function accountOption(account: Account): string {
  return `${accountKindLabel(account.kind)} ${shortIban(account.iban)} · ${formatMoney(account.balance, account.currency)}`
}

function amountForInput(apiAmount: string): string {
  const cents = typedAmountToCents(apiAmount)
  return cents === null ? apiAmount : formatCents(cents)
}

interface TransferFormProps {
  accounts: Account[]
  sources: Account[]
}

function TransferForm({ accounts, sources }: TransferFormProps) {
  const [params] = useSearchParams()
  const preselected = sources.find((account) => account.id === Number(params.get('din')))
  const repeating = params.has('catre') && params.has('suma')
  const [fromId, setFromId] = useState((preselected ?? sources[0]).id)
  const [iban, setIban] = useState(() => groupIban(params.get('catre') ?? ''))
  const [amount, setAmount] = useState(() => amountForInput(params.get('suma') ?? ''))
  const [description, setDescription] = useState(() => params.get('descriere') ?? '')
  const [confirming, setConfirming] = useState(repeating)
  const transfer = useTransfer()
  const beneficiaries = useBeneficiaries()
  const submitRef = useRef<HTMLButtonElement>(null)

  const source = sources.find((account) => account.id === fromId) ?? sources[0]
  const amountCents = typedAmountToCents(amount)
  const amountLabel = amountCents === null ? null : `${formatCents(amountCents)} ${source.currency}`
  const otherAccounts = accounts.filter((account) => account.id !== source.id)
  const recipient = beneficiaries.data?.find(
    (beneficiary) => beneficiary.iban === compactIban(iban),
  )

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

  function repeat(sent: SentTransfer) {
    const from = sources.find((account) => account.id === sent.from_account)
    if (from) {
      setFromId(from.id)
    }
    setIban(groupIban(sent.to_iban))
    setAmount(formatCents(toCents(sent.amount)))
    setDescription(sent.description)
    transfer.reset()
    setConfirming(true)
    // A repeat from the beneficiary sheet arrives before the sheet closes, and closing
    // hands focus back to the sheet's opener. Waiting a frame keeps focus on the button.
    requestAnimationFrame(() => submitRef.current?.focus())
  }

  if (transfer.isSuccess) {
    return (
      <TransferDone
        transaction={transfer.data}
        source={source}
        accounts={accounts}
        onStartOver={startOver}
      />
    )
  }

  return (
    <div className="grid grid-cols-1 items-start gap-6 md:grid-cols-[minmax(0,1fr)_24rem]">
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
              {sources.map((account) => (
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
          <Button
            ref={submitRef}
            type="submit"
            className="h-12 w-full"
            disabled={transfer.isPending}
          >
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

      <div className="flex flex-col gap-6">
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
              {recipient && <span className="block font-semibold">{recipient.name}</span>}
              {iban ? <span className="font-mono text-label">{groupIban(iban)}</span> : '—'}
            </SummaryRow>
            <SummaryRow label="Suma">
              <span className="font-semibold">{amountLabel ?? '—'}</span>
            </SummaryRow>
            {description && <SummaryRow label="Descriere">{description}</SummaryRow>}
          </dl>
        </aside>
        <BeneficiaryList
          onPick={(beneficiary) => editIban(groupIban(beneficiary.iban))}
          onRepeat={repeat}
        />
        <RecentTransfers accounts={accounts} onRepeat={repeat} />
      </div>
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
  accounts: Account[]
  onStartOver: () => void
}

function TransferDone({ transaction, source, accounts, onStartOver }: TransferDoneProps) {
  const iban = transaction.counterparty_iban
  const own = accounts.some((account) => account.iban === iban)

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
      {iban && !own && <SaveBeneficiary iban={iban} />}
      <div className="mt-8 flex flex-wrap gap-3">
        <Button onClick={onStartOver}>Fă alt transfer</Button>
        <ButtonLink variant="secondary" to={`/conturi?cont=${source.id}`}>
          Vezi în istoric
        </ButtonLink>
      </div>
    </section>
  )
}

function SaveBeneficiary({ iban }: { iban: string }) {
  const [name, setName] = useState('')
  const save = useSaveBeneficiary()
  const beneficiaries = useBeneficiaries()
  const known = beneficiaries.data?.some((beneficiary) => beneficiary.iban === iban) ?? true
  const error = save.error instanceof ApiError ? save.error : null
  const nameErrors = error?.fieldErrors.name
  const otherError = error && !nameErrors ? error.message : null

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    save.mutate({ name, iban })
  }

  if (save.isSuccess) {
    return (
      <p className="mt-6 border-t border-line pt-4">
        Beneficiar salvat: <span className="font-semibold">{save.data.name}</span>
      </p>
    )
  }
  if (known) {
    return null
  }

  return (
    <form
      noValidate
      onSubmit={submit}
      className="mt-6 flex flex-col gap-3 border-t border-line pt-4"
    >
      <Field label="Nume beneficiar" errors={nameErrors}>
        {({ id, describedBy, invalid }) => (
          <input
            id={id}
            value={name}
            onChange={(event) => {
              setName(event.target.value)
              save.reset()
            }}
            placeholder="De exemplu: Mihai Ionescu"
            autoComplete="off"
            aria-describedby={describedBy}
            aria-invalid={invalid}
            className={INPUT_CLASSES}
          />
        )}
      </Field>
      {otherError && <p className="text-bad">{otherError}</p>}
      <Button type="submit" variant="secondary" className="self-start" disabled={save.isPending}>
        {save.isPending ? 'Se salvează…' : 'Salvează beneficiarul'}
      </Button>
    </form>
  )
}

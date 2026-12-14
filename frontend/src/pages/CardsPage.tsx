import { useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router'

import { ApiError } from '../api/client'
import {
  useCardPayment,
  useCards,
  useCardStatus,
  useIssueCard,
  useMe,
  useRevealCard,
} from '../api/queries'
import type { Account, Card, CardDetails, CardNetwork } from '../api/types'
import { AccountStrip } from '../components/AccountStrip'
import { BankCard, CardPlaceholder } from '../components/BankCard'
import { Button } from '../components/Button'
import { DetailRow, DetailSheet } from '../components/DetailSheet'
import { Field, INPUT_CLASSES } from '../components/Field'
import { Segmented } from '../components/Segmented'
import { ErrorState, LoadingRows } from '../components/States'
import {
  accountKindLabel,
  formatExpiry,
  formatMoney,
  shortIban,
  typedAmountToApi,
} from '../lib/format'
import { useCountdown } from '../lib/useCountdown'

const DETAILS_VISIBLE_MS = 30_000

const NETWORK_OPTIONS: { value: CardNetwork; label: string }[] = [
  { value: 'visa', label: 'Visa' },
  { value: 'mastercard', label: 'Mastercard' },
]

const LAYOUT =
  'mt-6 grid grid-cols-1 items-start gap-6 md:grid-cols-[var(--container-card)_minmax(0,1fr)]'

export function CardsPage() {
  const me = useMe()
  const cards = useCards()

  return (
    <>
      <title>Carduri · ShieldBank</title>
      <h1 className="text-heading font-semibold">Carduri</h1>
      <div className="mt-6">
        {(me.isPending || cards.isPending) && <LoadingRows rows={4} />}
        {me.isError && <ErrorState error={me.error} onRetry={() => me.refetch()} />}
        {cards.isError && <ErrorState error={cards.error} onRetry={() => cards.refetch()} />}
        {me.data && cards.data && me.data.accounts.length === 0 && (
          <p>Nu ai încă niciun cont. Cardurile apar după ce banca îți deschide un cont.</p>
        )}
        {me.data && cards.data && me.data.accounts.length > 0 && (
          <CardsView accounts={me.data.accounts} cards={cards.data} />
        )}
      </div>
    </>
  )
}

function CardsView({ accounts, cards }: { accounts: Account[]; cards: Card[] }) {
  const [params, setParams] = useSearchParams()
  const selected =
    accounts.find((account) => account.id === Number(params.get('cont'))) ?? accounts[0]
  const card = cards.find((candidate) => candidate.account === selected.id)

  return (
    <>
      <AccountStrip
        accounts={accounts}
        selectedId={selected.id}
        onSelect={(accountId) => setParams({ cont: String(accountId) }, { replace: true })}
      />
      {card ? (
        <CardSection key={card.id} card={card} account={selected} />
      ) : (
        <NoCard key={selected.id} account={selected} />
      )}
    </>
  )
}

function CardSection({ card, account }: { card: Card; account: Account }) {
  const [details, setDetails] = useState<CardDetails | null>(null)
  const [deadline, setDeadline] = useState<number | null>(null)
  const remaining = useCountdown(deadline)
  const [asking, setAsking] = useState(false)
  const [revealAttempt, setRevealAttempt] = useState(0)
  const status = useCardStatus(card.id)
  const frozen = card.status === 'frozen'
  const shownDetails = remaining > 0 ? details : null

  function showDetails(revealed: CardDetails) {
    setDetails(revealed)
    setDeadline(Date.now() + DETAILS_VISIBLE_MS)
    setAsking(false)
  }

  function hideDetails() {
    setDetails(null)
    setDeadline(null)
  }

  return (
    <>
      <div className={LAYOUT}>
        <BankCard card={card} details={shownDetails} />
        <section
          aria-labelledby="card-info"
          className="rounded-panel border border-line bg-surface p-5 md:p-6"
        >
          <h2 id="card-info" className="text-title font-semibold">
            Detalii card
          </h2>
          <dl className="mt-2 flex flex-col">
            <DetailRow label="Cont">
              {accountKindLabel(account.kind)}{' '}
              <span className="font-mono text-muted">{shortIban(account.iban)}</span>
            </DetailRow>
            <DetailRow label="Rețea">
              {NETWORK_OPTIONS.find((option) => option.value === card.network)?.label}
            </DetailRow>
            <DetailRow label="Titular">{card.holder_name}</DetailRow>
            <DetailRow label="Valabil până la">
              {formatExpiry(card.expiry_month, card.expiry_year)}
            </DetailRow>
            <DetailRow label="Stare">{frozen ? 'Blocat temporar' : 'Activ'}</DetailRow>
          </dl>
          <div className="mt-6 flex flex-wrap gap-3">
            {shownDetails ? (
              <Button variant="secondary" onClick={hideDetails}>
                Ascunde datele ({remaining} s)
              </Button>
            ) : (
              <Button
                variant="secondary"
                onClick={() => {
                  setRevealAttempt((attempt) => attempt + 1)
                  setAsking(true)
                }}
              >
                Arată datele cardului
              </Button>
            )}
            <Button
              variant="secondary"
              disabled={status.isPending}
              onClick={() => status.mutate(frozen ? 'active' : 'frozen')}
            >
              {frozen ? 'Deblochează' : 'Blochează temporar'}
            </Button>
          </div>
          {status.isError && (
            <p role="alert" className="mt-3 text-bad">
              {status.error.message}
            </p>
          )}
        </section>
      </div>

      <CardPayment card={card} account={account} />

      <DetailSheet
        item={asking ? card : null}
        title="Datele cardului"
        onClose={() => setAsking(false)}
      >
        {(shown) => <RevealForm key={revealAttempt} cardId={shown.id} onRevealed={showDetails} />}
      </DetailSheet>
    </>
  )
}

interface RevealFormProps {
  cardId: number
  onRevealed: (details: CardDetails) => void
}

function RevealForm({ cardId, onRevealed }: RevealFormProps) {
  const [password, setPassword] = useState('')
  const reveal = useRevealCard(cardId)
  const error = reveal.error instanceof ApiError ? reveal.error : null
  const passwordErrors = error?.fieldErrors.password
  const generalError = error && !passwordErrors ? error.message : null

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    reveal.mutate(password, {
      onSuccess: (details) => {
        setPassword('')
        onRevealed(details)
      },
    })
  }

  return (
    <form noValidate onSubmit={submit} className="flex flex-col gap-5">
      <p>Scrie parola contului ca să vezi numărul complet și CVV-ul.</p>
      <Field label="Parola" errors={passwordErrors}>
        {({ id, describedBy, invalid }) => (
          <input
            id={id}
            type="password"
            value={password}
            onChange={(event) => {
              setPassword(event.target.value)
              reveal.reset()
            }}
            autoComplete="current-password"
            aria-describedby={describedBy}
            aria-invalid={invalid}
            className={INPUT_CLASSES}
          />
        )}
      </Field>
      <div aria-live="polite" className="flex flex-col gap-3">
        {generalError && <p className="text-bad">{generalError}</p>}
        <Button type="submit" className="h-12 w-full" disabled={reveal.isPending}>
          {reveal.isPending ? 'Se verifică…' : 'Arată datele'}
        </Button>
      </div>
    </form>
  )
}

function CardPayment({ card, account }: { card: Card; account: Account }) {
  const [merchant, setMerchant] = useState('')
  const [amount, setAmount] = useState('')
  const payment = useCardPayment(card.id)

  const error = payment.error instanceof ApiError ? payment.error : null
  const fieldErrors = error?.fieldErrors ?? {}
  const generalError = error && Object.keys(fieldErrors).length === 0 ? error.message : null

  function edited(setter: (value: string) => void) {
    return (value: string) => {
      setter(value)
      payment.reset()
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    payment.mutate({ merchant, amount: typedAmountToApi(amount) })
  }

  return (
    <section
      aria-labelledby="card-payment"
      className="mt-6 max-w-panel rounded-panel border border-line bg-surface p-5 md:p-8"
    >
      <h2 id="card-payment" className="text-title font-semibold">
        Simulează o plată cu cardul
      </h2>
      <p className="mt-1 text-label text-muted">
        Banii ies din cont ca la o plată adevărată, dar nu ajung la niciun comerciant.
      </p>
      <form noValidate onSubmit={submit} className="mt-5 flex flex-col gap-5">
        <Field label="Comerciant" errors={fieldErrors.merchant}>
          {({ id, describedBy, invalid }) => (
            <input
              id={id}
              value={merchant}
              onChange={(event) => edited(setMerchant)(event.target.value)}
              placeholder="De exemplu: Farmacia din colț"
              autoComplete="off"
              aria-describedby={describedBy}
              aria-invalid={invalid}
              className={INPUT_CLASSES}
            />
          )}
        </Field>
        <Field label="Suma" errors={fieldErrors.amount}>
          {({ id, describedBy, invalid }) => (
            <div className="relative">
              <input
                id={id}
                value={amount}
                onChange={(event) => edited(setAmount)(event.target.value)}
                inputMode="decimal"
                autoComplete="off"
                placeholder="0,00"
                aria-describedby={describedBy}
                aria-invalid={invalid}
                className={`${INPUT_CLASSES} pr-16 text-right`}
              />
              <span className="pointer-events-none absolute inset-y-0 right-3 flex items-center text-muted">
                {account.currency}
              </span>
            </div>
          )}
        </Field>
        <div aria-live="polite" className="flex flex-col gap-3">
          {generalError && <p className="text-bad">{generalError}</p>}
          {payment.isSuccess && (
            <p>
              Plată de {formatMoney(payment.data.amount, account.currency)} la{' '}
              {payment.variables.merchant}. Sold nou:{' '}
              <span className="font-semibold">
                {formatMoney(account.balance, account.currency)}
              </span>
              .
            </p>
          )}
          <Button
            type="submit"
            className="h-12 w-full md:w-auto md:self-start"
            disabled={payment.isPending}
          >
            {payment.isPending ? 'Se plătește…' : 'Plătește cu cardul'}
          </Button>
        </div>
      </form>
    </section>
  )
}

function NoCard({ account }: { account: Account }) {
  const [network, setNetwork] = useState<CardNetwork>('visa')
  const issue = useIssueCard()

  if (account.kind === 'credit') {
    return (
      <div className={LAYOUT}>
        <CardPlaceholder>
          <p>Contul ăsta n-are card.</p>
        </CardPlaceholder>
        <section className="rounded-panel border border-line bg-surface p-5 md:p-6">
          <p>
            Cardul de credit se cere din pagina{' '}
            <Link to="/credit" className="font-semibold underline underline-offset-4">
              Credit
            </Link>
            .
          </p>
        </section>
      </div>
    )
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    issue.mutate({ account: account.id, network })
  }

  return (
    <div className={LAYOUT}>
      <CardPlaceholder>
        <p>Contul ăsta n-are card.</p>
      </CardPlaceholder>
      <section
        aria-labelledby="issue-card"
        className="rounded-panel border border-line bg-surface p-5 md:p-6"
      >
        <h2 id="issue-card" className="text-title font-semibold">
          Emite un card pentru contul ăsta
        </h2>
        <p className="mt-1 text-label text-muted">
          Cardul e gata pe loc. Numărul complet și CVV-ul le vezi după ce scrii parola.
        </p>
        <form noValidate onSubmit={submit} className="mt-5 flex flex-col items-start gap-5">
          <Segmented
            legend="Rețea"
            name="network"
            options={NETWORK_OPTIONS}
            value={network}
            onChange={setNetwork}
          />
          {issue.isError && (
            <p role="alert" className="text-bad">
              {issue.error.message}
            </p>
          )}
          <Button type="submit" disabled={issue.isPending}>
            {issue.isPending ? 'Se emite…' : 'Emite cardul'}
          </Button>
        </form>
      </section>
    </div>
  )
}

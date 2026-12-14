import { useState } from 'react'
import { Link, useSearchParams } from 'react-router'

import { useCards, useMe } from '../api/queries'
import type { Account, Transaction } from '../api/types'
import { AccountStrip } from '../components/AccountStrip'
import { BalancePanel } from '../components/BalancePanel'
import { BankCard, CardPlaceholder } from '../components/BankCard'
import { ButtonLink } from '../components/Button'
import { CopyIbanButton } from '../components/CopyIbanButton'
import { ErrorState, LoadingRows, Skeleton } from '../components/States'
import { TransactionDetail } from '../components/TransactionDetail'
import { TransactionList } from '../components/TransactionList'
import { accountKindLabel, groupIban } from '../lib/format'
import { useDelayedFlag } from '../lib/useDelayedFlag'

export function AccountsPage() {
  const me = useMe()
  const [params, setParams] = useSearchParams()
  const [openTransaction, setOpenTransaction] = useState<Transaction | null>(null)

  if (me.isPending) {
    return <AccountsLoading />
  }
  if (me.isError) {
    return <ErrorState error={me.error} onRetry={() => me.refetch()} />
  }

  const { accounts } = me.data
  if (accounts.length === 0) {
    return (
      <>
        <title>Conturi · ShieldBank</title>
        <h1 className="text-heading font-semibold">Conturi</h1>
        <p className="mt-4 max-w-prose">
          Nu ai încă niciun cont deschis. Conturile apar aici după ce banca ți le deschide.
        </p>
      </>
    )
  }

  const selected =
    accounts.find((account) => account.id === Number(params.get('cont'))) ?? accounts[0]
  const transactions = selected.recent_transactions

  return (
    <>
      <title>Conturi · ShieldBank</title>
      <h1 className="sr-only">Conturi</h1>

      <div className="grid grid-cols-1 gap-6 md:grid-cols-[var(--container-card)_minmax(0,1fr)]">
        <AccountCard account={selected} />
        <BalancePanel
          accounts={accounts}
          transferHref={selected.kind === 'credit' ? '/transfer' : `/transfer?din=${selected.id}`}
        />
      </div>

      <div className="mt-6">
        <AccountStrip
          accounts={accounts}
          selectedId={selected.id}
          onSelect={(accountId) => setParams({ cont: String(accountId) }, { replace: true })}
        />
      </div>

      <section
        aria-labelledby="activity"
        className="mt-6 overflow-hidden rounded-panel border border-line bg-surface"
      >
        <div className="px-4 pt-4 md:px-6 md:pt-5">
          <div className="flex items-center justify-between gap-6">
            <h2 id="activity" className="text-title font-semibold">
              Activitate
            </h2>
            {transactions.length > 0 && (
              <ButtonLink
                variant="quiet"
                to={`/conturi/${selected.id}/istoric`}
                className="text-label"
              >
                Tot istoricul
              </ButtonLink>
            )}
          </div>
          <p className="flex flex-wrap items-center gap-x-3 text-label text-muted">
            <span>{accountKindLabel(selected.kind)}</span>
            <span className="font-mono">{groupIban(selected.iban)}</span>
            <CopyIbanButton iban={selected.iban} />
          </p>
        </div>

        {transactions.length > 0 && (
          <TransactionList transactions={transactions} onSelect={setOpenTransaction} />
        )}
        {transactions.length === 0 && selected.kind === 'credit' && (
          <p className="border-t border-line px-4 py-8 md:px-6">
            Contul ăsta nu are încă tranzacții. Plățile cu cardul de credit apar aici.
          </p>
        )}
        {transactions.length === 0 && selected.kind !== 'credit' && (
          <p className="border-t border-line px-4 py-8 md:px-6">
            Contul ăsta nu are încă tranzacții.{' '}
            <Link
              to={`/transfer?din=${selected.id}`}
              className="font-semibold underline underline-offset-4"
            >
              Trimite primii bani
            </Link>{' '}
            sau așteaptă o plată din alt cont.
          </p>
        )}
      </section>

      <TransactionDetail
        transaction={openTransaction}
        account={selected}
        onClose={() => setOpenTransaction(null)}
      />
    </>
  )
}

function AccountCard({ account }: { account: Account }) {
  const cards = useCards()

  if (cards.isPending) {
    return (
      <div aria-hidden="true" className="aspect-card w-full max-w-card rounded-panel bg-line" />
    )
  }
  if (cards.isError) {
    return (
      <CardPlaceholder>
        <p className="text-bad">{cards.error.message}</p>
        <button
          type="button"
          onClick={() => cards.refetch()}
          className="h-11 font-semibold underline underline-offset-4"
        >
          Încearcă din nou
        </button>
      </CardPlaceholder>
    )
  }

  const card = cards.data.find((candidate) => candidate.account === account.id)
  const cardsHref = `/carduri?cont=${account.id}`
  if (card) {
    return (
      <Link to={cardsHref} className="block w-full max-w-card rounded-panel">
        <span className="sr-only">Vezi cardul în pagina Carduri. </span>
        <BankCard card={card} />
      </Link>
    )
  }
  if (account.kind === 'credit') {
    return (
      <CardPlaceholder>
        <p>Cardul de credit se cere din pagina Credit.</p>
        <Link to="/credit" className="font-semibold underline underline-offset-4">
          Mergi la Credit
        </Link>
      </CardPlaceholder>
    )
  }
  return (
    <Link to={cardsHref} className="block w-full max-w-card rounded-panel">
      <CardPlaceholder>
        <p>Contul ăsta n-are card.</p>
        <p className="font-semibold underline underline-offset-4">Emite unul</p>
      </CardPlaceholder>
    </Link>
  )
}

function AccountsLoading() {
  const visible = useDelayedFlag()
  return (
    <div role="status" aria-label="Se încarcă conturile">
      {visible && (
        <>
          <div className="h-36 rounded-panel bg-primary md:h-40" />
          <div className="mt-6 flex h-24 gap-6 rounded-panel border border-line bg-surface p-5">
            <Skeleton className="h-full flex-1" />
            <Skeleton className="h-full flex-1" />
            <Skeleton className="h-full flex-1" />
          </div>
          <div className="mt-6 rounded-panel border border-line bg-surface px-6 py-4">
            <LoadingRows />
          </div>
        </>
      )}
    </div>
  )
}

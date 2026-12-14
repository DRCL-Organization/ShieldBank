import { useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router'

import { useAccountTransactions, useMe } from '../api/queries'
import type { Account, Transaction } from '../api/types'
import { ButtonLink } from '../components/Button'
import { ErrorState, LoadingRows } from '../components/States'
import { TransactionDetail } from '../components/TransactionDetail'
import { TransactionList } from '../components/TransactionList'
import { accountKindLabel, formatMoney, groupIban } from '../lib/format'

const PAGE_SIZE = 20

export function HistoryPage() {
  const accountId = Number(useParams().accountId)
  const me = useMe()

  if (me.isPending) {
    return <LoadingRows />
  }
  if (me.isError) {
    return <ErrorState error={me.error} onRetry={() => me.refetch()} />
  }

  const account = me.data.accounts.find((candidate) => candidate.id === accountId)
  if (account === undefined) {
    return (
      <>
        <title>Cont inexistent · ShieldBank</title>
        <h1 className="text-heading font-semibold">Contul nu există</h1>
        <p className="mt-4">
          Nu ai niciun cont cu adresa asta.{' '}
          <Link to="/conturi" className="font-semibold underline underline-offset-4">
            Întoarce-te la conturi
          </Link>
          .
        </p>
      </>
    )
  }

  return <AccountHistory account={account} />
}

function AccountHistory({ account }: { account: Account }) {
  const [params] = useSearchParams()
  const page = Math.max(1, Number.parseInt(params.get('pagina') ?? '1', 10) || 1)
  const history = useAccountTransactions(account.id, page)
  const [openTransaction, setOpenTransaction] = useState<Transaction | null>(null)
  const pageCount = history.data ? Math.max(1, Math.ceil(history.data.count / PAGE_SIZE)) : 1

  return (
    <>
      <title>{`Istoric ${accountKindLabel(account.kind)} · ShieldBank`}</title>
      <Link to={`/conturi?cont=${account.id}`} className="text-label text-muted hover:text-primary">
        Conturi
      </Link>
      <div className="mt-2 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-heading font-semibold">Istoric · {accountKindLabel(account.kind)}</h1>
          <p className="mt-1 font-mono text-label text-muted">{groupIban(account.iban)}</p>
        </div>
        <p className="text-title font-semibold">{formatMoney(account.balance, account.currency)}</p>
      </div>

      <section
        aria-label="Tranzacții"
        className="mt-6 overflow-hidden rounded-panel border border-line bg-surface"
      >
        {history.isPending && (
          <div className="px-4 md:px-6">
            <LoadingRows rows={8} />
          </div>
        )}
        {history.isError && (
          <div className="px-4 md:px-6">
            <ErrorState error={history.error} onRetry={() => history.refetch()} />
          </div>
        )}
        {history.data && history.data.results.length === 0 && (
          <p className="px-4 py-8 md:px-6">
            {page === 1
              ? 'Contul ăsta nu are încă tranzacții.'
              : 'Pagina asta e goală. Întoarce-te la prima pagină.'}
          </p>
        )}
        {history.data && history.data.results.length > 0 && (
          <div className={history.isPlaceholderData ? 'opacity-60' : ''}>
            <TransactionList transactions={history.data.results} onSelect={setOpenTransaction} />
          </div>
        )}
      </section>

      {history.data && history.data.count > PAGE_SIZE && (
        <nav aria-label="Pagini" className="mt-6 flex items-center justify-between gap-4">
          <PageLink page={page - 1} enabled={history.data.previous !== null}>
            Pagina anterioară
          </PageLink>
          <p className="text-label text-muted">
            Pagina {page} din {pageCount}
          </p>
          <PageLink page={page + 1} enabled={history.data.next !== null}>
            Pagina următoare
          </PageLink>
        </nav>
      )}

      <TransactionDetail
        transaction={openTransaction}
        account={account}
        onClose={() => setOpenTransaction(null)}
      />
    </>
  )
}

function PageLink({
  page,
  enabled,
  children,
}: {
  page: number
  enabled: boolean
  children: string
}) {
  if (!enabled) {
    return <span className="md:w-40" />
  }
  return (
    <ButtonLink variant="secondary" to={`?pagina=${page}`} className="text-label md:w-40">
      {children}
    </ButtonLink>
  )
}

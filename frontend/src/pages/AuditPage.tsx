import { useState } from 'react'
import { Link } from 'react-router'

import { ApiError } from '../api/client'
import { useAuditLog } from '../api/queries'
import type { AuditEntry } from '../api/types'
import { Button } from '../components/Button'
import { Segmented } from '../components/Segmented'
import { ErrorState, LoadingRows } from '../components/States'
import { formatDecimal, formatLogTime, plural } from '../lib/format'

const AUDIT_LIMIT = 100

type Filter = 'all' | 'blocked'

const FILTER_OPTIONS: { value: Filter; label: string }[] = [
  { value: 'all', label: 'Toate cererile' },
  { value: 'blocked', label: 'Doar blocate' },
]

const COLUMNS = ['Ora', 'IP', 'Email', 'Metodă', 'Cale', 'Status', 'Latență']

export function AuditPage() {
  const [filter, setFilter] = useState<Filter>('all')
  const audit = useAuditLog(AUDIT_LIMIT, filter === 'blocked')

  if (audit.error instanceof ApiError && audit.error.status === 403) {
    return (
      <>
        <title>Audit · ShieldBank</title>
        <h1 className="text-heading font-semibold">Audit</h1>
        <p className="mt-4 max-w-prose">
          Pagina de audit e doar pentru personalul băncii.{' '}
          <Link to="/conturi" className="font-semibold underline underline-offset-4">
            Întoarce-te la conturi
          </Link>
          .
        </p>
      </>
    )
  }

  return (
    <>
      <title>Audit · ShieldBank</title>
      <h1 className="text-heading font-semibold">Audit</h1>
      <p className="mt-2 max-w-prose">
        Ultimele {plural(AUDIT_LIMIT, 'cerere', 'cereri')} către API, cele mai noi primele. Cererile
        oprite de limita pe IP au statusul 429.
      </p>

      <div className="mt-6 flex flex-wrap items-end justify-between gap-4">
        <Segmented
          legend="Afișează"
          name="audit-filter"
          options={FILTER_OPTIONS}
          value={filter}
          onChange={setFilter}
        />
        <Button variant="secondary" onClick={() => audit.refetch()} disabled={audit.isFetching}>
          {audit.isFetching ? 'Se reîncarcă…' : 'Reîncarcă'}
        </Button>
      </div>

      <section
        aria-label="Cereri"
        className="mt-6 overflow-hidden rounded-panel border border-line bg-surface"
      >
        {audit.isPending && (
          <div className="px-4 md:px-6">
            <LoadingRows rows={8} />
          </div>
        )}
        {audit.isError && (
          <div className="px-4 md:px-6">
            <ErrorState error={audit.error} onRetry={() => audit.refetch()} />
          </div>
        )}
        {audit.data && audit.data.length === 0 && (
          <p className="px-4 py-8 md:px-6">
            {filter === 'blocked'
              ? 'Nicio cerere n-a fost blocată până acum.'
              : 'Nu există încă cereri înregistrate.'}
          </p>
        )}
        {audit.data && audit.data.length > 0 && <AuditTable entries={audit.data} />}
      </section>
    </>
  )
}

function AuditTable({ entries }: { entries: AuditEntry[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-label whitespace-nowrap">
        <thead>
          <tr className="border-b border-line text-muted">
            {COLUMNS.map((column) => (
              <th
                key={column}
                scope="col"
                className={`h-10 px-4 font-normal ${column === 'Latență' ? 'text-right' : 'text-left'}`}
              >
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {entries.map((entry) => (
            <tr key={entry.id} className="h-10 border-b border-line last:border-b-0">
              <td className="px-4">{formatLogTime(entry.created_at)}</td>
              <td className="px-4">{entry.ip}</td>
              <td className="px-4">{entry.email ?? <span className="text-muted">anonim</span>}</td>
              <td className="px-4">{entry.method}</td>
              <td className="px-4">{entry.path}</td>
              <td className={`px-4 ${entry.blocked ? 'font-semibold text-warning' : ''}`}>
                {entry.status_code}
              </td>
              <td className="px-4 text-right">{formatDecimal(entry.latency_ms, 1)} ms</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

import { useState, type FormEvent } from 'react'

import { ApiError } from '../api/client'
import {
  useBeneficiaries,
  useBeneficiaryPayments,
  useDeleteBeneficiary,
  useRenameBeneficiary,
} from '../api/queries'
import type { Beneficiary, SentTransfer } from '../api/types'
import { groupIban, shortIban } from '../lib/format'
import { Button } from './Button'
import { DetailRow, DetailSheet } from './DetailSheet'
import { Field, INPUT_CLASSES } from './Field'
import { SentTransferRow } from './RecentTransfers'
import { ErrorState, LoadingRows } from './States'

interface BeneficiaryListProps {
  onPick: (beneficiary: Beneficiary) => void
  onRepeat: (transfer: SentTransfer) => void
}

export function BeneficiaryList({ onPick, onRepeat }: BeneficiaryListProps) {
  const beneficiaries = useBeneficiaries()
  const [openId, setOpenId] = useState<number | null>(null)
  const open = beneficiaries.data?.find((beneficiary) => beneficiary.id === openId) ?? null

  return (
    <section
      aria-labelledby="beneficiaries"
      className="rounded-panel border border-line bg-surface p-5 md:p-6"
    >
      <h2 id="beneficiaries" className="text-title font-semibold">
        Beneficiari
      </h2>
      {beneficiaries.isPending && <LoadingRows rows={2} />}
      {beneficiaries.isError && (
        <ErrorState error={beneficiaries.error} onRetry={() => beneficiaries.refetch()} />
      )}
      {beneficiaries.data && beneficiaries.data.length === 0 && (
        <p className="mt-2 text-label text-muted">
          Nu ai beneficiari salvați. După un transfer către un IBAN nou, îl poți salva cu un clic.
        </p>
      )}
      {beneficiaries.data && beneficiaries.data.length > 0 && (
        <ul className="mt-2 flex flex-col">
          {beneficiaries.data.map((beneficiary) => (
            <li
              key={beneficiary.id}
              className="flex items-center gap-3 border-b border-line last:border-b-0"
            >
              <button
                type="button"
                onClick={() => onPick(beneficiary)}
                className="flex min-w-0 flex-1 flex-col items-start py-3 text-left"
              >
                <span className="sr-only">Trimite către </span>
                <span className="max-w-full truncate font-semibold">{beneficiary.name}</span>
                <span className="font-mono text-label text-muted">
                  {shortIban(beneficiary.iban)}
                </span>
              </button>
              <Button
                variant="quiet"
                className="text-label"
                aria-label={`Detalii pentru ${beneficiary.name}`}
                onClick={() => setOpenId(beneficiary.id)}
              >
                Detalii
              </Button>
            </li>
          ))}
        </ul>
      )}

      <DetailSheet item={open} title="Beneficiar" onClose={() => setOpenId(null)}>
        {(shown) => (
          <BeneficiaryDetails
            key={shown.id}
            beneficiary={shown}
            onRepeat={(transfer) => {
              setOpenId(null)
              onRepeat(transfer)
            }}
          />
        )}
      </DetailSheet>
    </section>
  )
}

interface BeneficiaryDetailsProps {
  beneficiary: Beneficiary
  onRepeat: (transfer: SentTransfer) => void
}

function BeneficiaryDetails({ beneficiary, onRepeat }: BeneficiaryDetailsProps) {
  const [name, setName] = useState(beneficiary.name)
  const [confirmingDelete, setConfirmingDelete] = useState(false)
  const rename = useRenameBeneficiary(beneficiary.id)
  const remove = useDeleteBeneficiary(beneficiary.id)
  const payments = useBeneficiaryPayments(beneficiary.id)

  const renameError = rename.error instanceof ApiError ? rename.error : null
  const nameErrors = renameError?.fieldErrors.name
  const unchanged = name === beneficiary.name

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    rename.mutate(name)
  }

  return (
    <>
      <form noValidate onSubmit={submit} className="flex flex-col gap-3">
        <Field label="Nume" errors={nameErrors}>
          {({ id, describedBy, invalid }) => (
            <input
              id={id}
              value={name}
              onChange={(event) => {
                setName(event.target.value)
                rename.reset()
              }}
              autoComplete="off"
              aria-describedby={describedBy}
              aria-invalid={invalid}
              className={INPUT_CLASSES}
            />
          )}
        </Field>
        {renameError && !nameErrors && <p className="text-bad">{renameError.message}</p>}
        <Button
          type="submit"
          variant="secondary"
          className="self-start"
          disabled={rename.isPending || unchanged}
        >
          {rename.isSuccess && unchanged ? 'Nume salvat' : 'Salvează numele'}
        </Button>
      </form>

      <dl className="flex flex-col">
        <DetailRow label="IBAN">
          <span className="font-mono text-label">{groupIban(beneficiary.iban)}</span>
        </DetailRow>
      </dl>

      <section aria-labelledby="beneficiary-payments">
        <h3 id="beneficiary-payments" className="text-label font-semibold">
          Plăți anterioare
        </h3>
        {payments.isPending && <LoadingRows rows={2} />}
        {payments.isError && (
          <ErrorState error={payments.error} onRetry={() => payments.refetch()} />
        )}
        {payments.data && payments.data.length === 0 && (
          <p className="mt-2 text-label text-muted">Nu i-ai trimis încă bani.</p>
        )}
        {payments.data && payments.data.length > 0 && (
          <ul className="mt-1 flex flex-col">
            {payments.data.map((transfer) => (
              <SentTransferRow
                key={transfer.id}
                transfer={transfer}
                recipient={beneficiary.name}
                onRepeat={onRepeat}
              />
            ))}
          </ul>
        )}
      </section>

      <div aria-live="polite" className="flex flex-col items-start gap-3">
        {remove.isError && <p className="text-bad">{remove.error.message}</p>}
        {confirmingDelete ? (
          <div className="flex flex-wrap gap-3">
            <Button disabled={remove.isPending} onClick={() => remove.mutate()}>
              {remove.isPending ? 'Se șterge…' : 'Confirmă ștergerea'}
            </Button>
            <Button variant="quiet" onClick={() => setConfirmingDelete(false)}>
              Anulează
            </Button>
          </div>
        ) : (
          <Button variant="secondary" onClick={() => setConfirmingDelete(true)}>
            Șterge beneficiarul
          </Button>
        )}
      </div>
    </>
  )
}

import { useEffect, useState } from 'react'

type CopyStatus = 'idle' | 'copied' | 'failed'

const LABELS: Record<CopyStatus, string> = {
  idle: 'Copiază IBAN',
  copied: 'Copiat',
  failed: 'Copiază-l manual',
}

export function CopyIbanButton({ iban }: { iban: string }) {
  const [status, setStatus] = useState<CopyStatus>('idle')

  useEffect(() => {
    if (status === 'idle') {
      return
    }
    const timer = window.setTimeout(() => setStatus('idle'), 2000)
    return () => window.clearTimeout(timer)
  }, [status])

  if (!navigator.clipboard) {
    return null
  }

  return (
    <button
      type="button"
      onClick={() =>
        navigator.clipboard.writeText(iban).then(
          () => setStatus('copied'),
          () => setStatus('failed'),
        )
      }
      className="h-11 text-label font-semibold text-primary underline-offset-4 hover:underline"
    >
      <span aria-live="polite">{LABELS[status]}</span>
    </button>
  )
}

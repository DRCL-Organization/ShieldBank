import { useDelayedFlag } from '../lib/useDelayedFlag'
import { Button } from './Button'

export function Skeleton({ className }: { className: string }) {
  return <div aria-hidden="true" className={`rounded-control bg-canvas ${className}`} />
}

export function LoadingRows({ rows = 5 }: { rows?: number }) {
  const visible = useDelayedFlag()
  return (
    <div role="status" aria-label="Se încarcă" className="flex flex-col">
      {visible &&
        Array.from({ length: rows }, (_, index) => (
          <div key={index} className="flex h-12 items-center gap-4 border-b border-line">
            <Skeleton className="h-4 w-12" />
            <Skeleton className="h-4 flex-1" />
            <Skeleton className="h-4 w-24" />
          </div>
        ))}
    </div>
  )
}

interface ErrorStateProps {
  error: Error
  onRetry?: () => void
}

export function ErrorState({ error, onRetry }: ErrorStateProps) {
  return (
    <div role="alert" className="flex flex-col items-start gap-4 py-6">
      <p className="text-bad">{error.message}</p>
      {onRetry && (
        <Button variant="secondary" onClick={onRetry}>
          Încearcă din nou
        </Button>
      )}
    </div>
  )
}

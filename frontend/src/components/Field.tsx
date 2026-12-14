import { useId, type ReactNode } from 'react'

interface FieldProps {
  label: string
  errors?: string[]
  hint?: ReactNode
  children: (control: {
    id: string
    describedBy: string | undefined
    invalid: boolean
  }) => ReactNode
}

export function Field({ label, errors = [], hint, children }: FieldProps) {
  const id = useId()
  const errorId = `${id}-error`
  const hintId = `${id}-hint`
  const describedBy =
    [errors.length > 0 ? errorId : null, hint ? hintId : null].filter(Boolean).join(' ') ||
    undefined

  return (
    <div className="flex flex-col gap-2">
      <label htmlFor={id} className="text-label font-semibold">
        {label}
      </label>
      {children({ id, describedBy, invalid: errors.length > 0 })}
      {errors.length > 0 && (
        <p id={errorId} className="text-label text-bad">
          {errors.join(' ')}
        </p>
      )}
      {hint && (
        <div id={hintId} className="text-label text-muted">
          {hint}
        </div>
      )}
    </div>
  )
}

export const INPUT_CLASSES =
  'h-12 w-full rounded-control border border-muted bg-surface px-3 text-body text-primary placeholder:text-muted aria-invalid:border-bad'

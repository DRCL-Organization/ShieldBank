import { useEffect, useId, useRef, useState, type ReactNode } from 'react'

interface DetailSheetProps<Item> {
  item: Item | null
  title: string
  onClose: () => void
  children: (item: Item) => ReactNode
}

export function DetailSheet<Item>({ item, title, onClose, children }: DetailSheetProps<Item>) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const titleId = useId()
  const [shown, setShown] = useState(item)
  if (item !== null && item !== shown) {
    setShown(item)
  }

  useEffect(() => {
    const dialog = dialogRef.current
    if (dialog === null) {
      return
    }
    if (item !== null && !dialog.open) {
      dialog.showModal()
    }
    if (item === null && dialog.open) {
      dialog.close()
    }
  }, [item])

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={titleId}
      className="detail-sheet"
      onClose={onClose}
      onClick={(event) => {
        if (event.target === event.currentTarget) {
          event.currentTarget.close()
        }
      }}
    >
      {shown !== null && (
        <div className="flex h-full flex-col gap-8 px-6 pt-6 pb-10">
          <div className="flex items-center justify-between">
            <h2 id={titleId} className="text-title font-semibold">
              {title}
            </h2>
            <button
              type="button"
              onClick={() => dialogRef.current?.close()}
              className="-mr-2 h-11 px-2 text-label font-semibold underline-offset-4 hover:underline"
            >
              Închide
            </button>
          </div>
          {children(shown)}
        </div>
      )}
    </dialog>
  )
}

export function DetailRow({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-6 border-b border-line py-3">
      <dt className="shrink-0 text-label text-muted">{label}</dt>
      <dd className="min-w-0 text-right break-words">{children}</dd>
    </div>
  )
}

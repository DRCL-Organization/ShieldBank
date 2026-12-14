export function ShieldMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true" className={className}>
      <path
        d="M16 2 4 6.5V15c0 7.4 5 13.2 12 15 7-1.8 12-7.6 12-15V6.5L16 2Z"
        fill="currentColor"
      />
      <path d="M16 6.3 8 9.3V15c0 5.2 3.3 9.4 8 10.9V6.3Z" className="fill-surface" />
    </svg>
  )
}

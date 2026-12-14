import { useEffect, useState } from 'react'

import { onRateLimit } from '../api/client'
import { useCountdown } from '../lib/useCountdown'
import { plural } from '../lib/format'

export function RateLimitBanner() {
  const [until, setUntil] = useState<number | null>(null)
  const remaining = useCountdown(until)

  useEffect(() => onRateLimit((seconds) => setUntil(Date.now() + seconds * 1000)), [])

  if (remaining === 0) {
    return null
  }

  return (
    <div className="mx-auto max-w-page px-4 pt-6 md:px-6">
      <p
        role="status"
        className="rounded-control border border-warning bg-surface px-4 py-3 text-warning"
      >
        Prea multe cereri. Încearcă din nou peste {plural(remaining, 'secundă', 'secunde')}.
      </p>
    </div>
  )
}

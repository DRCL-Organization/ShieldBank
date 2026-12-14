import { useEffect, useState } from 'react'

function secondsUntil(deadline: number | null): number {
  if (deadline === null) {
    return 0
  }
  return Math.max(0, Math.ceil((deadline - Date.now()) / 1000))
}

export function useCountdown(deadline: number | null): number {
  const [remaining, setRemaining] = useState(() => secondsUntil(deadline))

  useEffect(() => {
    setRemaining(secondsUntil(deadline))
    if (deadline === null) {
      return
    }
    const timer = window.setInterval(() => {
      const next = secondsUntil(deadline)
      setRemaining(next)
      if (next === 0) {
        window.clearInterval(timer)
      }
    }, 250)
    return () => window.clearInterval(timer)
  }, [deadline])

  return remaining
}

import { useEffect, useState } from 'react'

export function useDelayedFlag(delayMs = 500): boolean {
  const [visible, setVisible] = useState(false)
  useEffect(() => {
    const timer = window.setTimeout(() => setVisible(true), delayMs)
    return () => window.clearTimeout(timer)
  }, [delayMs])
  return visible
}

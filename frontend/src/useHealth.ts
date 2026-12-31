import { useEffect, useState } from 'react'
import { checkHealth } from './health.ts'

export type HealthStatus = 'connecting' | 'connected' | 'failed'

export function useHealth() {
  const [status, setStatus] = useState<HealthStatus>('connecting')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    checkHealth(controller.signal).then(
      () => {
        if (!controller.signal.aborted) setStatus('connected')
      },
      () => {
        if (!controller.signal.aborted) setStatus('failed')
      },
    )

    return () => controller.abort()
  }, [attempt])

  function retry() {
    setStatus('connecting')
    setAttempt((current) => current + 1)
  }

  return { status, retry }
}

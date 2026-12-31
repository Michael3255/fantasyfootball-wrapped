import { useEffect, useState } from 'react'
import { fetchRecap, RecapNotReady, type Recap } from './recap.ts'

export type RecapState =
  | { status: 'loading' }
  | { status: 'ready'; recap: Recap }
  | { status: 'failed'; message: string }

const NO_ANSWER = 'The backend didn’t answer. Check that it’s running, then try again.'

export function useRecap() {
  const [state, setState] = useState<RecapState>({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    fetchRecap(controller.signal).then(
      (recap) => {
        if (!controller.signal.aborted) setState({ status: 'ready', recap })
      },
      (error: unknown) => {
        if (controller.signal.aborted) return
        const message = error instanceof RecapNotReady ? error.message : NO_ANSWER
        setState({ status: 'failed', message })
      },
    )

    return () => controller.abort()
  }, [attempt])

  function retry() {
    setState({ status: 'loading' })
    setAttempt((current) => current + 1)
  }

  return { state, retry }
}

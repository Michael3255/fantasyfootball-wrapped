const TIMEOUT_MS = 5000

/** Resolves when the backend says it is running, and throws in every other case. */
export async function checkHealth(signal: AbortSignal): Promise<void> {
  const response = await fetch('/api/health/', {
    signal: AbortSignal.any([signal, AbortSignal.timeout(TIMEOUT_MS)]),
  })
  if (!response.ok) {
    throw new Error(`Health check failed with status ${response.status}`)
  }

  const body: unknown = await response.json()
  const isOk =
    typeof body === 'object' && body !== null && 'status' in body && body.status === 'ok'
  if (!isOk) {
    throw new Error('Health check returned an unexpected answer')
  }
}

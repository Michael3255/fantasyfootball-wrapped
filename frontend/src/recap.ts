export type Beat = {
  /** "figure" is a number or short phrase that should fill the screen. */
  style: 'line' | 'figure'
  text: string
}

export type StoryCard = {
  id: string
  kind: 'story'
  beats: Beat[]
  facts: { label: string; value: string }[]
}

export type PlayerCard = {
  id: string
  kind: 'player'
  season: number
  name: string
  position: string
  result: string
  stats: { label: string; value: string }[]
  signature: string
}

export type Card = StoryCard | PlayerCard

export type Recap = {
  season: number
  cards: Card[]
}

/** The backend explained what is wrong in words meant for the person reading. */
export class RecapNotReady extends Error {}

const TIMEOUT_MS = 10_000

export async function fetchRecap(signal: AbortSignal): Promise<Recap> {
  const response = await fetch('/api/recap/', {
    signal: AbortSignal.any([signal, AbortSignal.timeout(TIMEOUT_MS)]),
  })
  // A backend error page isn't JSON, but it does show that the backend is running.
  const body: unknown = await response.json().catch(() => null)

  if (response.status === 404 && hasDetail(body)) {
    throw new RecapNotReady(body.detail)
  }
  if (response.status === 500) {
    throw new RecapNotReady(
      'The backend hit an error while writing your recap. Its terminal window has the details.',
    )
  }
  if (!response.ok || !isRecap(body)) {
    throw new Error(`The recap request failed with status ${response.status}`)
  }
  return body
}

function hasDetail(body: unknown): body is { detail: string } {
  return (
    typeof body === 'object' &&
    body !== null &&
    'detail' in body &&
    typeof body.detail === 'string'
  )
}

function isRecap(body: unknown): body is Recap {
  return (
    typeof body === 'object' &&
    body !== null &&
    'cards' in body &&
    Array.isArray(body.cards) &&
    body.cards.length > 0
  )
}

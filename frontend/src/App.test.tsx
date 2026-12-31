import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import App from './App.tsx'
import type { Recap } from './recap.ts'

afterEach(cleanup)

// Invented for these tests. It is never shown in the app.
const testRecap: Recap = {
  season: 2026,
  cards: [
    {
      id: 'one',
      kind: 'story',
      beats: [{ style: 'figure', text: 'First test card' }],
      facts: [{ label: 'Test points', value: '12.34' }],
    },
    {
      id: 'two',
      kind: 'story',
      beats: [{ style: 'line', text: 'Second test card' }],
      facts: [],
    },
  ],
}

function stubFetch() {
  const fetchMock = vi.fn<typeof fetch>()
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

async function openRecap() {
  const fetchMock = stubFetch().mockResolvedValue(Response.json(testRecap))
  render(<App />)
  await screen.findByText(/your 2026 season is ready/i)
  return fetchMock
}

/** The text of the one card that isn't inert, so the one a person can use. */
function currentCard() {
  const active = document.querySelectorAll('.deck-card:not([inert])')
  expect(active).toHaveLength(1)
  return active[0].textContent
}

test('says it is loading until the backend answers', () => {
  stubFetch().mockReturnValue(new Promise(() => {}))
  render(<App />)

  expect(screen.getByRole('heading').textContent).toBe('League Wrapped')
  expect(screen.getByRole('status').textContent).toMatch(/digging up/i)
  expect(screen.queryByRole('button')).toBeNull()
})

test('starts on the title card when the recap is ready', async () => {
  const fetchMock = await openRecap()

  expect(fetchMock.mock.calls[0][0]).toBe('/api/recap/')
  expect(currentCard()).toMatch(/league wrapped/i)
})

test('moves with the arrow keys and stops at both ends', async () => {
  await openRecap()

  await userEvent.keyboard('{ArrowLeft}')
  expect(currentCard()).toMatch(/league wrapped/i)
  await userEvent.keyboard('{ArrowRight}')
  expect(currentCard()).toContain('First test card')
  expect(currentCard()).toContain('12.34')
  await userEvent.keyboard('{ArrowRight}{ArrowRight}{ArrowRight}')
  expect(currentCard()).toContain('Second test card')
  await userEvent.keyboard('{ArrowLeft}')
  expect(currentCard()).toContain('First test card')
})

test('moves with the buttons', async () => {
  await openRecap()

  await userEvent.click(screen.getByRole('button', { name: 'Next card' }))
  expect(currentCard()).toContain('First test card')
  await userEvent.click(screen.getByRole('button', { name: 'Previous card' }))
  expect(currentCard()).toMatch(/league wrapped/i)
})

test('puts keyboard focus on the new card, so it is read out and can scroll', async () => {
  await openRecap()

  await userEvent.keyboard('{ArrowRight}')

  expect(document.activeElement?.textContent).toContain('First test card')
})

test('shows what the backend says when there is no season yet', async () => {
  stubFetch().mockResolvedValue(
    Response.json({ detail: 'Run download_season first.' }, { status: 404 }),
  )
  render(<App />)

  await screen.findByText('Run download_season first.')
  screen.getByRole('button', { name: 'Try again' })
})

test('says so when the backend hits an error', async () => {
  stubFetch().mockResolvedValue(new Response('<!doctype html>', { status: 500 }))
  render(<App />)

  await screen.findByText(/hit an error/)
})

test.each([
  ['the request fails', () => Promise.reject(new TypeError('Failed to fetch'))],
  ['nothing is behind the proxy', () => Promise.resolve(new Response(null, { status: 502 }))],
  ['the answer is not JSON', () => Promise.resolve(new Response('<!doctype html>'))],
  ['the answer has no cards', () => Promise.resolve(Response.json({ season: 2026 }))],
])('offers another try when %s', async (_reason, answer) => {
  stubFetch().mockImplementation(answer)
  render(<App />)

  await screen.findByRole('button', { name: 'Try again' })
  expect(screen.getByRole('status').textContent).toMatch(/didn’t answer/)
})

test('stops waiting when the backend takes too long', async () => {
  const timeout = new AbortController()
  vi.spyOn(AbortSignal, 'timeout').mockReturnValue(timeout.signal)
  stubFetch().mockImplementation(
    (_url, options) =>
      new Promise((_resolve, reject) => {
        options?.signal?.addEventListener('abort', () => reject(new Error('Timed out')))
      }),
  )
  render(<App />)

  timeout.abort()

  await screen.findByRole('button', { name: 'Try again' })
})

test('loads the recap after trying again', async () => {
  const secondAnswer = Promise.withResolvers<Response>()
  stubFetch()
    .mockRejectedValueOnce(new TypeError('Failed to fetch'))
    .mockReturnValueOnce(secondAnswer.promise)
  render(<App />)

  await userEvent.click(await screen.findByRole('button', { name: 'Try again' }))

  const message = screen.getByRole('status')
  expect(message.textContent).toMatch(/digging up/i)
  expect(document.activeElement).toBe(message)

  secondAnswer.resolve(Response.json(testRecap))
  await screen.findByText(/is ready/i)
  expect(screen.queryByRole('button', { name: 'Try again' })).toBeNull()
})

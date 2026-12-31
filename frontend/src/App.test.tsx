import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import App from './App.tsx'

afterEach(cleanup)

function stubFetch() {
  const fetchMock = vi.fn<typeof fetch>()
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

test('says it is connecting until the backend answers', () => {
  stubFetch().mockReturnValue(new Promise(() => {}))
  render(<App />)

  expect(screen.getByRole('heading').textContent).toBe('League Wrapped')
  expect(screen.getByRole('status').textContent).toMatch(/connecting/i)
})

test('shows that the backend is connected', async () => {
  const fetchMock = stubFetch().mockResolvedValue(Response.json({ status: 'ok' }))
  render(<App />)

  await screen.findByText('Backend connected')
  expect(fetchMock.mock.calls[0][0]).toBe('/api/health/')
  expect(screen.queryByRole('button')).toBeNull()
})

test.each([
  ['the request fails', () => Promise.reject(new TypeError('Failed to fetch'))],
  ['the backend returns an error', () => Promise.resolve(new Response(null, { status: 500 }))],
  ['the answer is not JSON', () => Promise.resolve(new Response('<!doctype html>'))],
  ['the answer is not ok', () => Promise.resolve(Response.json({ status: 'down' }))],
])('offers another try when %s', async (_reason, answer) => {
  stubFetch().mockImplementation(answer)
  render(<App />)

  await screen.findByRole('button', { name: 'Try again' })
  expect(screen.getByRole('status').textContent).toMatch(/didn’t answer/)
})

test('connects after trying again', async () => {
  stubFetch()
    .mockRejectedValueOnce(new TypeError('Failed to fetch'))
    .mockResolvedValueOnce(Response.json({ status: 'ok' }))
  render(<App />)

  await userEvent.click(await screen.findByRole('button', { name: 'Try again' }))

  await screen.findByText('Backend connected')
  expect(screen.queryByRole('button')).toBeNull()
})

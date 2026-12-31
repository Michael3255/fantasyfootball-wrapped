import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { PlayerCard } from './PlayerCard.tsx'
import type { PlayerCard as PlayerCardData } from './recap.ts'

const drawCardImage = vi.hoisted(() => vi.fn<(card: PlayerCardData) => Promise<Blob>>())
vi.mock('./cardImage.ts', () => ({ drawCardImage }))

afterEach(cleanup)

// Invented for these tests. It is never shown in the app.
const testCard: PlayerCardData = {
  id: 'player-card',
  kind: 'player',
  season: 2026,
  name: 'Test team 1',
  position: 'Test position',
  result: 'Test result',
  stats: [
    { label: 'Test offense', value: '1st of 3' },
    { label: 'Test sleep', value: 'None' },
  ],
  signature: 'Test move',
}

test('shows everything that is printed on the card', () => {
  render(<PlayerCard card={testCard} isActive />)

  const article = screen.getByRole('article')
  expect(screen.getByRole('heading').textContent).toBe('Test team 1')
  for (const text of ['2026', 'Test position', 'Test result', 'Test move']) {
    expect(article.textContent).toContain(text)
  }
  expect(screen.getAllByRole('term').map((term) => term.textContent)).toEqual([
    'Test offense',
    'Test sleep',
  ])
  expect(screen.getAllByRole('definition').map((value) => value.textContent)).toEqual([
    '1st of 3',
    'None',
  ])
})

test('hides the decoration from screen readers', () => {
  const { container } = render(<PlayerCard card={testCard} isActive={false} />)

  expect(container.querySelector('.player-foil')?.getAttribute('aria-hidden')).toBe('true')
  expect(container.querySelector('.player-glare')?.getAttribute('aria-hidden')).toBe('true')
})

test('saves the card as an image', async () => {
  drawCardImage.mockResolvedValue(new Blob())
  vi.stubGlobal('URL', { createObjectURL: () => 'blob:test', revokeObjectURL: () => {} })
  const saved: string[] = []
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (
    this: HTMLAnchorElement,
  ) {
    saved.push(this.download)
  })
  render(<PlayerCard card={testCard} isActive />)

  await userEvent.click(screen.getByRole('button', { name: 'Save as image' }))

  expect(drawCardImage).toHaveBeenCalledWith(testCard)
  expect(saved).toEqual(['league-wrapped-2026.png'])
})

test('says so when the image could not be made', async () => {
  drawCardImage.mockRejectedValue(new Error('No image'))
  render(<PlayerCard card={testCard} isActive />)

  await userEvent.click(screen.getByRole('button', { name: 'Save as image' }))

  await screen.findByText(/didn’t work/)
  screen.getByRole('button', { name: 'Save as image' })
})

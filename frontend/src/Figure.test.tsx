import { cleanup, render } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import { Figure } from './Figure.tsx'

afterEach(cleanup)

test.each(['12.50', '32 tests.', 'Zero tests.'])('shows %s at once without motion', (text) => {
  const { container } = render(<Figure text={text} isActive isStill delay={0} />)

  const shown = container.cloneNode(true) as HTMLElement
  shown.querySelectorAll('.visually-hidden, .count-space').forEach((node) => node.remove())
  expect(shown.textContent).toBe(text)
})

test('screen readers get the final text while it counts', () => {
  const { container } = render(<Figure text="32 tests." isActive isStill={false} delay={5} />)

  expect(container.querySelector('.visually-hidden')?.textContent).toBe('32 tests.')
})

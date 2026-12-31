import { motion, useReducedMotion } from 'motion/react'
import type { CSSProperties } from 'react'
import type { StoryCard as StoryCardData } from './recap.ts'
import './StoryCard.css'

/** Longer stories get smaller type, so the punchline is on screen without scrolling. */
const ROOMY_LENGTH = 100

/** Seconds between one line and the next, so each one has time to land. */
const PAUSE = 1.1
const slam = { type: 'spring', stiffness: 260, damping: 26 } as const

type StoryCardProps = {
  card: StoryCardData
  isActive: boolean
}

export function StoryCard({ card, isActive }: StoryCardProps) {
  const reduceMotion = useReducedMotion()
  const length = card.beats.reduce((total, beat) => total + beat.text.length, 0)
  const scale = Math.min(1, Math.sqrt(ROOMY_LENGTH / length))

  function reveal(position: number) {
    // The first line is always there, so a half-swiped card is never blank.
    const isShown = isActive || position === 0
    return {
      initial: false,
      animate: { opacity: isShown ? 1 : 0, x: isShown ? 0 : -48 },
      transition: isActive
        ? { ...slam, delay: reduceMotion ? 0 : position * PAUSE }
        : { duration: 0 },
    }
  }

  return (
    <article className="story">
      <div className="beats" style={{ '--scale': scale } as CSSProperties}>
        {card.beats.map((beat, position) => (
          <motion.p key={position} className={`beat beat-${beat.style}`} {...reveal(position)}>
            {beat.text}
          </motion.p>
        ))}
      </div>
      {card.facts.length > 0 && (
        <motion.dl className="facts" {...reveal(card.beats.length)}>
          {card.facts.map((fact) => (
            <div key={fact.label}>
              <dt>{fact.label}</dt>
              <dd>{fact.value}</dd>
            </div>
          ))}
        </motion.dl>
      )}
    </article>
  )
}

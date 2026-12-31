import { motion, useReducedMotion } from 'motion/react'
import type { CSSProperties } from 'react'
import { Figure } from './Figure.tsx'
import type { Beat, StoryCard as StoryCardData } from './recap.ts'
import './StoryCard.css'

/** Longer stories get smaller type, so the punchline is on screen without scrolling. */
const ROOMY_LENGTH = 100

/** Seconds between one line and the next, so each one has time to land. */
const PAUSE = 1.1
const slide = { type: 'spring', stiffness: 260, damping: 26 } as const
const slam = { type: 'spring', stiffness: 420, damping: 24 } as const

/** Lines slide in from the side. Figures drop in from close to the viewer. */
const hidden = {
  line: { opacity: 0, x: -48 },
  figure: { opacity: 0, scale: 2.4 },
}
/** How the first line waits on a card that is only half on screen. */
const waiting = {
  line: { opacity: 1, x: 0 },
  figure: { opacity: 1, scale: 1.3 },
}
const landed = { opacity: 1, x: 0, scale: 1 }

type StoryCardProps = {
  card: StoryCardData
  isActive: boolean
}

export function StoryCard({ card, isActive }: StoryCardProps) {
  const reduceMotion = useReducedMotion()
  const length = card.beats.reduce((total, beat) => total + beat.text.length, 0)
  const scale = Math.min(1, Math.sqrt(ROOMY_LENGTH / length))

  function delayOf(position: number) {
    return reduceMotion ? 0 : position * PAUSE
  }

  function reveal(position: number, style: Beat['style']) {
    // The first line is always there, so a half-swiped card is never blank.
    const isShown = isActive || position === 0
    return {
      initial: false,
      animate: isActive ? landed : isShown ? waiting[style] : hidden[style],
      transition: isActive
        ? { ...(style === 'figure' ? slam : slide), delay: delayOf(position) }
        : { duration: 0 },
    }
  }

  return (
    <article className="story">
      <div className="beats" style={{ '--scale': scale } as CSSProperties}>
        {card.beats.map((beat, position) => (
          <motion.p
            key={position}
            className={`beat beat-${beat.style}`}
            style={{ '--letters': beat.text.length } as CSSProperties}
            {...reveal(position, beat.style)}
          >
            {beat.style === 'figure' ? (
              <Figure
                text={beat.text}
                isActive={isActive}
                isStill={reduceMotion ?? false}
                delay={delayOf(position)}
              />
            ) : (
              beat.text
            )}
          </motion.p>
        ))}
      </div>
      {card.facts.length > 0 && (
        <motion.dl className="facts" {...reveal(card.beats.length, 'line')}>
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

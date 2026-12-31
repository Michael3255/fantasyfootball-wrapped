import { animate, motion, useMotionValue, useReducedMotion, type PanInfo } from 'motion/react'
import { useEffect, useRef, useState, type MouseEvent, type ReactNode } from 'react'
import { flushSync } from 'react-dom'
import './Deck.css'

const snap = { type: 'spring', stiffness: 320, damping: 36 } as const

/** How far, as a share of the screen, or how fast a drag must go to change cards. */
const MIN_DISTANCE = 0.25
const MIN_SPEED = 500

/** How many background colors there are in Deck.css. Neighbors never match. */
const TONES = 6

type DeckProps = {
  /** Each card is told whether it is the one on screen. */
  children: ((isActive: boolean) => ReactNode)[]
}

export function Deck({ children: cards }: DeckProps) {
  const viewportRef = useRef<HTMLDivElement>(null)
  const trackRef = useRef<HTMLDivElement>(null)
  const isDragging = useRef(false)
  const wasDragged = useRef(false)
  const x = useMotionValue(0)
  const reduceMotion = useReducedMotion()
  const [index, setIndex] = useState(0)
  const [width, setWidth] = useState(0)
  const last = cards.length - 1

  function goTo(target: number) {
    const next = Math.min(Math.max(target, 0), last)
    setIndex(next)
    animate(x, -next * width, reduceMotion ? { duration: 0 } : snap)
    return next
  }

  /** Keys and swipes also move focus, so the new card is read out and can be scrolled. */
  function goToAndFocus(target: number) {
    let next = index
    // The new card can't take focus until React has made it active.
    flushSync(() => {
      next = goTo(target)
    })
    if (next === index) return
    const card = trackRef.current!.children[next] as HTMLElement
    card.scrollTop = 0
    card.focus({ preventScroll: true })
  }

  useEffect(() => {
    setWidth(viewportRef.current!.clientWidth)
  }, [])

  useEffect(() => {
    // Stay on the same card when the window changes size.
    function handleResize() {
      const newWidth = viewportRef.current!.clientWidth
      setWidth(newWidth)
      x.jump(-index * newWidth)
    }
    window.addEventListener('resize', handleResize)
    return () => window.removeEventListener('resize', handleResize)
  }, [index, x])

  useEffect(() => {
    function handleKey(event: KeyboardEvent) {
      if (event.altKey || event.ctrlKey || event.metaKey || isDragging.current) return
      if (event.key === 'ArrowRight') goToAndFocus(index + 1)
      if (event.key === 'ArrowLeft') goToAndFocus(index - 1)
    }
    window.addEventListener('keydown', handleKey)
    return () => window.removeEventListener('keydown', handleKey)
  })

  function handleDragEnd(_event: unknown, { offset, velocity }: PanInfo) {
    isDragging.current = false
    // Scrolling a tall card also ends up here, and must not change cards.
    const isSideways = Math.abs(offset.x) > Math.abs(offset.y)
    const isFast = Math.abs(velocity.x) > MIN_SPEED && velocity.x * offset.x > 0
    const isFar = Math.abs(offset.x) > width * MIN_DISTANCE
    goToAndFocus(isSideways && (isFast || isFar) ? index - Math.sign(offset.x) : index)
  }

  /** Letting go of a drag over a button also counts as a click, but isn't meant as one. */
  function handleClick(event: MouseEvent) {
    // Pressing a button with the keyboard has no click count.
    if (wasDragged.current && event.detail > 0) event.stopPropagation()
  }

  return (
    <main className="deck" ref={viewportRef}>
      {/* The buttons come first, so the card is the next thing a screen reader reaches. */}
      {last > 0 && (
        <nav className="deck-nav" aria-label="Cards">
          <button type="button" onClick={() => goTo(index - 1)} aria-disabled={index === 0}>
            <span aria-hidden="true">←</span>
            <span className="visually-hidden">Previous card</span>
          </button>
          <p role="status">
            <span className="visually-hidden">Card </span>
            {index + 1} <span aria-hidden="true">/</span>
            <span className="visually-hidden">of</span> {cards.length}
          </p>
          <button type="button" onClick={() => goTo(index + 1)} aria-disabled={index === last}>
            <span aria-hidden="true">→</span>
            <span className="visually-hidden">Next card</span>
          </button>
        </nav>
      )}

      <motion.div
        ref={trackRef}
        className="deck-track"
        style={{ x }}
        drag={last > 0 ? 'x' : false}
        dragDirectionLock
        dragConstraints={{ left: -last * width, right: 0 }}
        dragElastic={0.15}
        dragMomentum={false}
        onDragStart={() => {
          isDragging.current = true
          wasDragged.current = true
        }}
        onPointerDownCapture={() => {
          wasDragged.current = false
        }}
        onClickCapture={handleClick}
        onDragEnd={handleDragEnd}
      >
        {cards.map((renderCard, position) => (
          <div
            className="deck-card"
            key={position}
            data-tone={position % TONES}
            tabIndex={-1}
            inert={position !== index}
          >
            {renderCard(position === index)}
          </div>
        ))}
      </motion.div>
    </main>
  )
}

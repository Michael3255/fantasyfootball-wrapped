import {
  animate,
  motion,
  useMotionValue,
  useReducedMotion,
  useSpring,
  useTransform,
} from 'motion/react'
import { useEffect, useRef, useState, type CSSProperties, type PointerEvent } from 'react'
import { drawCardImage } from './cardImage.ts'
import type { PlayerCard as PlayerCardData } from './recap.ts'
import './PlayerCard.css'

/** Degrees the card leans when the pointer is at its edge. */
const MAX_TILT = 12
const follow = { stiffness: 170, damping: 20, mass: 0.6 }

type PlayerCardProps = {
  card: PlayerCardData
  isActive: boolean
}

export function PlayerCard({ card, isActive }: PlayerCardProps) {
  const reduceMotion = useReducedMotion()
  const stageRef = useRef<HTMLDivElement>(null)
  // Where the light is: 0 is the middle of the card, and -1 and 1 are its edges.
  const lightX = useMotionValue(0)
  const lightY = useMotionValue(0)
  const x = useSpring(lightX, follow)
  const y = useSpring(lightY, follow)

  const rotateX = useTransform(y, [-1, 1], [MAX_TILT, -MAX_TILT])
  const rotateY = useTransform(x, [-1, 1], [-MAX_TILT, MAX_TILT])
  // The layers move by different amounts, which gives the flat card some depth.
  const spectrumX = useTransform(x, [-1, 1], ['-20%', '20%'])
  const spectrumY = useTransform(y, [-1, 1], ['-12%', '12%'])
  const streakX = useTransform(x, [-1, 1], ['-75%', '75%'])
  const yearX = useTransform(x, [-1, 1], ['3%', '-3%'])
  const yearY = useTransform(y, [-1, 1], ['3%', '-3%'])
  const glareX = useTransform(x, [-1, 1], ['-25%', '25%'])
  const glareY = useTransform(y, [-1, 1], ['-25%', '25%'])

  useEffect(() => {
    if (!isActive || reduceMotion) return
    // One turn through the light when the card arrives, to show off the foil.
    const turn = { duration: 1.3, times: [0, 0.3, 0.7, 1], ease: 'easeInOut' as const }
    const turns = [
      animate(lightX, [0, -1, 0.9, 0], turn),
      animate(lightY, [0, 0.5, -0.4, 0], turn),
    ]
    return () => {
      turns.forEach((animation) => animation.stop())
      lightX.set(0)
      lightY.set(0)
    }
  }, [isActive, reduceMotion, lightX, lightY])

  // Only watches the pointer, so the deck still gets every swipe and scroll.
  function handlePointerMove(event: PointerEvent) {
    if (reduceMotion || !isActive) return
    // The stage doesn't tilt, so its edges stay put while the card moves.
    const stage = stageRef.current!.getBoundingClientRect()
    // The person takes over from the arrival turn.
    lightX.stop()
    lightY.stop()
    lightX.set(shareFromMiddle(event.clientX, stage.left, stage.width))
    lightY.set(shareFromMiddle(event.clientY, stage.top, stage.height))
  }

  function handlePointerLeave() {
    lightX.set(0)
    lightY.set(0)
  }

  return (
    <article className="player" onPointerMove={handlePointerMove} onPointerLeave={handlePointerLeave}>
      <div className="player-stage" ref={stageRef}>
        <motion.div className="player-card" style={{ rotateX, rotateY, transformPerspective: 1100 }}>
          {/* A shiny sheet with ink printed over it, like a real foil card. */}
          <div className="player-foil" aria-hidden="true">
            <motion.div className="player-spectrum" style={{ x: spectrumX, y: spectrumY }} />
            <motion.div className="player-streak" style={{ x: streakX }} />
            <div className="player-print">
              <div className="player-art">
                <div className="player-slants" />
                <motion.span className="player-year" style={{ x: yearX, y: yearY }}>
                  {String(card.season).slice(-2)}
                </motion.span>
              </div>
            </div>
          </div>

          <div className="player-text">
            <div className="player-top">
              <p className="player-season">
                <span>{card.season}</span>
              </p>
              <p className="player-result">
                <span>{card.result}</span>
              </p>
            </div>
            <div className="player-who">
              <h2 className="player-name" style={{ '--fit': nameFit(card.name) } as CSSProperties}>
                {card.name}
              </h2>
              <p className="player-position">
                <span>{card.position}</span>
              </p>
            </div>
            <div className="player-record">
              <dl className="player-stats">
                {card.stats.map((stat) => (
                  <div key={stat.label}>
                    <dt>{stat.label}</dt>
                    <dd>{stat.value}</dd>
                  </div>
                ))}
              </dl>
              <p className="player-signature">
                <span>Signature move</span> <strong>{card.signature}</strong>
              </p>
            </div>
          </div>

          <motion.div
            className="player-glare"
            style={{ x: glareX, y: glareY }}
            aria-hidden="true"
          />
        </motion.div>
      </div>
      <SaveButton card={card} />
    </article>
  )
}

function SaveButton({ card }: { card: PlayerCardData }) {
  const [hasFailed, setHasFailed] = useState(false)

  async function handleSave() {
    setHasFailed(false)
    try {
      const url = URL.createObjectURL(await drawCardImage(card))
      const link = document.createElement('a')
      link.href = url
      link.download = `league-wrapped-${card.season}.png`
      link.click()
      // Some browsers start the download a moment after the click.
      setTimeout(() => URL.revokeObjectURL(url), 10_000)
    } catch {
      setHasFailed(true)
    }
  }

  return (
    <div className="player-save">
      <p role="status">{hasFailed && 'That didn’t work. Try again?'}</p>
      <button type="button" onClick={handleSave}>
        Save as image
      </button>
    </div>
  )
}

function shareFromMiddle(position: number, start: number, size: number) {
  const share = ((position - start) / size) * 2 - 1
  return Math.min(Math.max(share, -1), 1)
}

/** Characters the longest line needs room for, when a name may use two lines. */
function nameFit(name: string) {
  const longestWord = Math.max(...name.split(/\s+/).map((word) => word.length))
  const halfOfName = name.length / 2 + 2
  return Math.max(longestWord, Math.min(halfOfName, name.length), 6)
}

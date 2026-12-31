import { animate, motion, useMotionValue, useTransform } from 'motion/react'
import { useEffect } from 'react'

type FigureProps = {
  text: string
  /** Waits at zero until this turns true, then counts up. */
  isActive: boolean
  /** Shows the final number at once, for people who want less motion. */
  isStill: boolean
  /** Seconds to wait first, so it starts as the figure lands. */
  delay: number
}

/** Big text such as "187.25" or "32 pickups." whose number counts up. */
export function Figure({ text, isActive, isStill, delay }: FigureProps) {
  const [number] = text.match(/^\d+(\.\d+)?/) ?? ['']
  const goal = Number(number)
  const decimals = number.split('.')[1]?.length ?? 0
  const value = useMotionValue(isStill ? goal : 0)
  const shown = useTransform(value, (latest) => latest.toFixed(decimals))

  useEffect(() => {
    value.set(isStill ? goal : 0)
    if (isStill || !isActive) return
    const count = animate(value, goal, { delay, duration: 0.9, ease: [0.16, 1, 0.3, 1] })
    return () => count.stop()
  }, [isActive, isStill, goal, delay, value])

  if (!number) return text
  return (
    <>
      <span className="visually-hidden">{text}</span>
      <span aria-hidden="true">
        {/* The final number holds the space, so nothing moves while it counts. */}
        <span className="count">
          <span className="count-space">{number}</span>
          <motion.span className="count-number">{shown}</motion.span>
        </span>
        {text.slice(number.length)}
      </span>
    </>
  )
}

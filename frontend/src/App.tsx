import { MotionConfig } from 'motion/react'
import { TitleCard } from './TitleCard.tsx'
import { useHealth } from './useHealth.ts'

export default function App() {
  const { status, retry } = useHealth()

  return (
    // "user" turns off movement for people who ask their device for less motion.
    <MotionConfig reducedMotion="user">
      <TitleCard status={status} onRetry={retry} />
    </MotionConfig>
  )
}

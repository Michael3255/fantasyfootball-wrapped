import { motion } from 'motion/react'
import { useRef } from 'react'
import type { HealthStatus } from './useHealth.ts'
import './TitleCard.css'

const messages: Record<HealthStatus, string> = {
  connecting: 'Connecting to the backend…',
  connected: 'Backend connected',
  failed: 'The backend didn’t answer. Check that it’s running, then try again.',
}

const slam = { type: 'spring', stiffness: 260, damping: 24 } as const
const wipe = { type: 'spring', stiffness: 90, damping: 20 } as const

type TitleCardProps = {
  status: HealthStatus
  onRetry: () => void
}

export function TitleCard({ status, onRetry }: TitleCardProps) {
  const messageRef = useRef<HTMLParagraphElement>(null)
  const isConnected = status === 'connected'
  const panelPosition = { x: isConnected ? '0%' : '-110%' }

  function handleRetry() {
    // The button is about to disappear, so keep keyboard focus next to it.
    messageRef.current?.focus()
    onRetry()
  }

  return (
    <main className="title-card" data-status={status}>
      {/* Two slanted panels sweep across once the backend answers. */}
      <div className="panels" aria-hidden="true">
        <motion.div
          className="panel panel-light"
          initial={false}
          animate={panelPosition}
          transition={wipe}
        />
        <motion.div
          className="panel panel-bold"
          initial={false}
          animate={panelPosition}
          transition={{ ...wipe, delay: isConnected ? 0.12 : 0 }}
        />
      </div>

      <h1 className="title">
        <motion.span initial={{ x: '-100%' }} animate={{ x: 0 }} transition={slam}>
          League
        </motion.span>{' '}
        <motion.span
          initial={{ x: '100%' }}
          animate={{ x: 0 }}
          transition={{ ...slam, delay: 0.1 }}
        >
          Wrapped
        </motion.span>
      </h1>

      <div className="status">
        <p ref={messageRef} role="status" tabIndex={-1}>
          {messages[status]}
        </p>
        {status === 'failed' && (
          <button type="button" onClick={handleRetry}>
            Try again
          </button>
        )}
      </div>
    </main>
  )
}

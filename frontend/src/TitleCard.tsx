import { motion } from 'motion/react'
import { useRef } from 'react'
import type { RecapState } from './useRecap.ts'
import './TitleCard.css'

const slam = { type: 'spring', stiffness: 260, damping: 24 } as const
const wipe = { type: 'spring', stiffness: 90, damping: 20 } as const

type TitleCardProps = {
  state: RecapState
  onRetry: () => void
}

export function TitleCard({ state, onRetry }: TitleCardProps) {
  const messageRef = useRef<HTMLParagraphElement>(null)
  const isReady = state.status === 'ready'
  const panelPosition = { x: isReady ? '0%' : '-110%' }

  function handleRetry() {
    // The button is about to disappear, so keep keyboard focus next to it.
    messageRef.current?.focus()
    onRetry()
  }

  return (
    <div className="title-card" data-status={state.status}>
      {/* Two slanted panels sweep across once the recap is ready. */}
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
          transition={{ ...wipe, delay: isReady ? 0.12 : 0 }}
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
          {messageFor(state)}
        </p>
        {state.status === 'failed' && (
          <button type="button" onClick={handleRetry}>
            Try again
          </button>
        )}
      </div>
    </div>
  )
}

function messageFor(state: RecapState) {
  if (state.status === 'loading') return 'Digging up your season…'
  if (state.status === 'failed') return state.message
  return `Your ${state.recap.season} season is ready. Swipe, or use the arrow keys.`
}

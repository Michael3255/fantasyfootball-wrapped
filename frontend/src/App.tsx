import { MotionConfig } from 'motion/react'
import { Deck } from './Deck.tsx'
import { PlayerCard } from './PlayerCard.tsx'
import { StoryCard } from './StoryCard.tsx'
import { TitleCard } from './TitleCard.tsx'
import { useRecap } from './useRecap.ts'

export default function App() {
  const { state, retry } = useRecap()
  const cards = state.status === 'ready' ? state.recap.cards : []

  return (
    // "user" turns off movement for people who ask their device for less motion.
    <MotionConfig reducedMotion="user">
      <Deck>
        {[
          () => <TitleCard key="title" state={state} onRetry={retry} />,
          ...cards.map((card) => (isActive: boolean) =>
            card.kind === 'player' ? (
              <PlayerCard key={card.id} card={card} isActive={isActive} />
            ) : (
              <StoryCard key={card.id} card={card} isActive={isActive} />
            ),
          ),
        ]}
      </Deck>
    </MotionConfig>
  )
}

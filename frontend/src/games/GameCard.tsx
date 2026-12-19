import type { GameSummary } from '../api/games'
import { MetacriticScore } from '../components/MetacriticScore'
import { MediaCard } from '../media/MediaCard'

export function GameCard({ game }: { game: GameSummary }) {
  return (
    <MediaCard
      to={`/games/${game.id}`}
      title={game.name}
      imageUrl={game.image_url}
      released={game.released}
      genres={game.genres}
      score={game.metacritic !== null && <MetacriticScore score={game.metacritic} />}
    >
      <p className="mt-1 text-sm text-slate-400">{game.platforms.join(', ')}</p>
    </MediaCard>
  )
}

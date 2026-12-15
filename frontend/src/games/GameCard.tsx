import { Link, useLocation } from 'react-router'
import type { GameSummary } from '../api/games'
import { MetacriticScore } from '../components/MetacriticScore'
import type { BackLink } from './backLink'

export function GameCard({ game }: { game: GameSummary }) {
  const { search } = useLocation()
  const backLink: BackLink = { to: `/${search}`, label: 'Back to search' }
  return (
    <li className="relative overflow-hidden rounded-xl border border-slate-800 bg-slate-900/60 focus-within:border-indigo-400 hover:border-slate-600">
      <div className="aspect-video bg-slate-800">
        {game.image_url && (
          <img src={game.image_url} alt="" loading="lazy" className="size-full object-cover" />
        )}
      </div>
      <div className="p-4">
        <div className="flex items-start justify-between gap-3">
          <h2 className="font-semibold">
            {/* after:inset-0 stretches the link over the whole card. */}
            <Link
              to={`/games/${game.id}`}
              state={backLink}
              className="outline-none after:absolute after:inset-0"
            >
              {game.name}
            </Link>
          </h2>
          {game.metacritic !== null && <MetacriticScore score={game.metacritic} />}
        </div>
        <p className="mt-1 text-sm text-slate-400">
          {[game.released?.slice(0, 4), game.genres.slice(0, 3).join(', ')]
            .filter(Boolean)
            .join(' · ')}
        </p>
        <p className="mt-1 text-sm text-slate-400">{game.platforms.join(', ')}</p>
      </div>
    </li>
  )
}

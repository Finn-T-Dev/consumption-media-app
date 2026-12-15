import type { ReactNode } from 'react'
import { Link, useLocation, useParams } from 'react-router'
import { ApiError, getErrorMessage } from '../api/client'
import type { GameDetails } from '../api/games'
import { ErrorMessage } from '../components/ErrorMessage'
import { MetacriticScore } from '../components/MetacriticScore'
import type { BackLink } from '../games/backLink'
import { formatDate, formatList } from '../games/format'
import { useGame } from '../games/hooks'
import { useGameReviews } from '../reviews/hooks'
import { ReviewSection } from '../reviews/ReviewSection'
import { NotFoundPage } from './NotFoundPage'

export function GamePage() {
  const { gameId = '' } = useParams()
  const game = useGame(gameId)
  const location = useLocation()
  // Set by the link that led here; missing if the address was opened directly.
  const backLink = (location.state as BackLink | null) ?? { to: '/', label: 'Back to search' }

  // 404: no such game. 422: the address isn't a number, as in /games/abc.
  if (game.error instanceof ApiError && [404, 422].includes(game.error.status)) {
    return <NotFoundPage />
  }
  return (
    <>
      <Link to={backLink.to} className="text-sm text-indigo-300 hover:text-indigo-200">
        ← {backLink.label}
      </Link>
      <div className="mt-4">
        {game.isPending && (
          <p role="status" className="text-slate-400">
            Loading…
          </p>
        )}
        {game.isError && <ErrorMessage>{getErrorMessage(game.error)}</ErrorMessage>}
        {game.data && <Details game={game.data} />}
      </div>
    </>
  )
}

function Details({ game }: { game: GameDetails }) {
  return (
    <article>
      {game.image_url && (
        <img src={game.image_url} alt="" className="h-56 w-full rounded-xl object-cover sm:h-80" />
      )}
      <h1 className="mt-6 text-3xl font-bold">{game.name}</h1>
      {game.original_name && <p className="mt-1 text-slate-400">{game.original_name}</p>}

      <dl className="mt-6 grid gap-x-8 gap-y-4 sm:grid-cols-2">
        <Fact label="Metacritic">
          {game.metacritic === null ? 'No score' : <MetacriticScore score={game.metacritic} />}
        </Fact>
        <Fact label="Our users' score">
          <OurScore gameId={game.id} />
        </Fact>
        <Fact label="RAWG user score">
          {game.rawg_rating === null
            ? 'No ratings'
            : `${game.rawg_rating.toFixed(1)} out of 5 (${game.rawg_rating_count.toLocaleString()} ratings)`}
        </Fact>
        <Fact label="Developers">{formatList(game.developers)}</Fact>
        <Fact label="Publishers">{formatList(game.publishers)}</Fact>
        <Fact label="Platforms">{formatList(game.platforms)}</Fact>
        <Fact label="Genres">{formatList(game.genres)}</Fact>
        <Fact label="Released">{formatDate(game.released)}</Fact>
      </dl>

      {game.description && (
        <section className="mt-8">
          <h2 className="text-xl font-semibold">About</h2>
          <p className="mt-2 max-w-prose whitespace-pre-line text-slate-300">{game.description}</p>
        </section>
      )}

      <p className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-sm">
        {game.website && <ExternalLink href={game.website}>Official website</ExternalLink>}
        <ExternalLink href={game.rawg_url}>View on RAWG</ExternalLink>
      </p>

      <ReviewSection gameId={game.id} />
    </article>
  )
}

/** Uses the same cached request as ReviewSection, so this doesn't fetch anything twice. */
function OurScore({ gameId }: { gameId: number }) {
  const { data, isError } = useGameReviews(gameId)
  if (!data) return isError ? 'Unavailable' : 'Loading…'
  if (data.average_score === null) return 'No reviews yet'
  const count = data.reviews.length
  return `${data.average_score} out of 10 (${count} ${count === 1 ? 'review' : 'reviews'})`
}

function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-sm text-slate-400">{label}</dt>
      <dd className="mt-0.5">{children}</dd>
    </div>
  )
}

function ExternalLink({ href, children }: { href: string; children: string }) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer"
      className="text-indigo-300 hover:text-indigo-200"
    >
      {children}
    </a>
  )
}

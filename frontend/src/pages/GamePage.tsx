import { useParams } from 'react-router'
import type { GameDetails } from '../api/games'
import type { MediaRef } from '../api/reviews'
import { MetacriticScore } from '../components/MetacriticScore'
import { useGame } from '../games/hooks'
import { DetailsLayout } from '../media/DetailsLayout'
import { formatDate, formatList } from '../media/format'
import { ExternalLink, Fact, MediaDetails, OurScore } from '../media/MediaDetails'

export function GamePage() {
  const { gameId = '' } = useParams()
  return (
    <DetailsLayout query={useGame(gameId)} searchPage="/">
      {(game) => <Details game={game} />}
    </DetailsLayout>
  )
}

function Details({ game }: { game: GameDetails }) {
  const media: MediaRef = { type: 'game', id: game.id }
  return (
    <MediaDetails
      media={media}
      title={game.name}
      originalTitle={game.original_name}
      imageUrl={game.image_url}
      description={game.description}
      facts={
        <>
          <Fact label="Metacritic">
            {game.metacritic === null ? 'No score' : <MetacriticScore score={game.metacritic} />}
          </Fact>
          <Fact label="Our users' score">
            <OurScore media={media} />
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
        </>
      }
      links={
        <>
          {game.website && <ExternalLink href={game.website}>Official website</ExternalLink>}
          <ExternalLink href={game.rawg_url}>View on RAWG</ExternalLink>
        </>
      }
    />
  )
}

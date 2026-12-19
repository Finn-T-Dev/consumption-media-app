import { useParams } from 'react-router'
import type { MovieDetails } from '../api/movies'
import type { MediaRef } from '../api/reviews'
import { DetailsLayout } from '../media/DetailsLayout'
import { formatDate, formatList, formatRuntime } from '../media/format'
import { ExternalLink, Fact, MediaDetails, OurScore } from '../media/MediaDetails'
import { useMovie } from '../movies/hooks'

export function MoviePage() {
  const { movieId = '' } = useParams()
  return (
    <DetailsLayout query={useMovie(movieId)} searchPage="/movies">
      {(movie) => <Details movie={movie} />}
    </DetailsLayout>
  )
}

function Details({ movie }: { movie: MovieDetails }) {
  const media: MediaRef = { type: 'movie', id: movie.id }
  return (
    <MediaDetails
      media={media}
      title={movie.title}
      originalTitle={movie.original_title}
      tagline={movie.tagline}
      imageUrl={movie.image_url}
      description={movie.description}
      facts={
        <>
          <Fact label="Our users' score">
            <OurScore media={media} />
          </Fact>
          <Fact label="TMDB user score">
            {movie.tmdb_rating === null
              ? 'No ratings'
              : `${movie.tmdb_rating.toFixed(1)} out of 10 (${movie.tmdb_rating_count.toLocaleString()} ratings)`}
          </Fact>
          <Fact label={movie.directors.length > 1 ? 'Directors' : 'Director'}>
            {formatList(movie.directors)}
          </Fact>
          <Fact label="Cast">{formatList(movie.cast)}</Fact>
          <Fact label="Genres">{formatList(movie.genres)}</Fact>
          <Fact label="Runtime">{formatRuntime(movie.runtime_minutes)}</Fact>
          <Fact label="Released">{formatDate(movie.released)}</Fact>
        </>
      }
      links={
        <>
          {movie.website && <ExternalLink href={movie.website}>Official website</ExternalLink>}
          <ExternalLink href={movie.tmdb_url}>View on TMDB</ExternalLink>
        </>
      }
    />
  )
}

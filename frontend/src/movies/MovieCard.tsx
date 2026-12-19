import type { MovieSummary } from '../api/movies'
import { MediaCard } from '../media/MediaCard'

export function MovieCard({ movie }: { movie: MovieSummary }) {
  return (
    <MediaCard
      to={`/movies/${movie.id}`}
      title={movie.title}
      imageUrl={movie.image_url}
      released={movie.released}
      genres={movie.genres}
      score={
        movie.tmdb_rating !== null && (
          <span
            title="TMDB user score, out of 10"
            className="inline-block rounded bg-slate-700 px-2 py-0.5 text-sm font-bold text-white"
          >
            <span className="sr-only">TMDB user score: </span>
            {movie.tmdb_rating.toFixed(1)}
          </span>
        )
      }
    />
  )
}

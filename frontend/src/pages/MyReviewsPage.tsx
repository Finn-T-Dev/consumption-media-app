import { Link } from 'react-router'
import { getErrorMessage } from '../api/client'
import { mediaPath, type MediaType, type MyReview } from '../api/reviews'
import { ErrorMessage } from '../components/ErrorMessage'
import type { BackLink } from '../media/backLink'
import { useMyReviews } from '../reviews/hooks'
import { summarise } from '../reviews/summary'

const BACK_HERE: BackLink = { to: '/my-reviews', label: 'Back to my reviews' }
const TYPE_LABELS: Record<MediaType, string> = { game: 'Game', movie: 'Movie' }

export function MyReviewsPage() {
  const { data: reviews, error } = useMyReviews()
  return (
    <>
      <h1 className="text-2xl font-bold">My reviews</h1>
      <div className="mt-6">
        {!reviews &&
          (error ? (
            <ErrorMessage>{getErrorMessage(error)}</ErrorMessage>
          ) : (
            <p role="status" className="text-slate-400">
              Loading…
            </p>
          ))}
        {reviews?.length === 0 && (
          <p className="text-slate-400">
            You haven't reviewed anything yet. Find a{' '}
            <Link to="/" className="text-indigo-300 hover:text-indigo-200">
              game
            </Link>{' '}
            or a{' '}
            <Link to="/movies" className="text-indigo-300 hover:text-indigo-200">
              movie
            </Link>{' '}
            to review.
          </p>
        )}
        {reviews && reviews.length > 0 && (
          <ul className="space-y-3">
            {reviews.map((review) => (
              <ReviewRow key={`${review.media_type}-${review.media_id}`} review={review} />
            ))}
          </ul>
        )}
      </div>
    </>
  )
}

function ReviewRow({ review }: { review: MyReview }) {
  return (
    <li className="relative flex items-center gap-4 overflow-hidden rounded-xl border border-slate-800 bg-slate-900/60 pr-4 focus-within:border-indigo-400 hover:border-slate-600">
      <div className="aspect-video w-28 shrink-0 self-stretch bg-slate-800 sm:w-40">
        {review.image_url && (
          <img src={review.image_url} alt="" loading="lazy" className="size-full object-cover" />
        )}
      </div>
      <div className="min-w-0 flex-1 py-3">
        <h2 className="font-semibold">
          {/* after:inset-0 stretches the link over the whole row. */}
          <Link
            to={mediaPath({ type: review.media_type, id: review.media_id })}
            state={BACK_HERE}
            className="outline-none after:absolute after:inset-0"
          >
            {review.title}
          </Link>
        </h2>
        <p className="mt-1 text-sm text-slate-400">
          {TYPE_LABELS[review.media_type]} · {summarise(review)}
        </p>
        <p className={`text-sm ${review.would_recommend ? 'text-green-300' : 'text-red-300'}`}>
          {review.would_recommend ? 'Recommended' : 'Not recommended'}
        </p>
      </div>
      <p className="text-right">
        <span className="sr-only">Overall score: </span>
        <span className="text-2xl font-bold">{review.overall_score}</span>
        <span className="text-sm text-slate-400"> / 10</span>
      </p>
    </li>
  )
}

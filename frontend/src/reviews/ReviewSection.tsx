import { useState } from 'react'
import { getErrorMessage } from '../api/client'
import type { MediaRef } from '../api/reviews'
import { useCurrentUser } from '../auth/hooks'
import { Button } from '../components/Button'
import { ErrorMessage } from '../components/ErrorMessage'
import { useDeleteReview, useReviews } from './hooks'
import { ReviewCard } from './ReviewCard'
import { ReviewForm } from './ReviewForm'

/** Everyone's reviews of a game or movie, with yours first and the form to write or edit it. */
export function ReviewSection({ media }: { media: MediaRef }) {
  const { data: user } = useCurrentUser()
  const { data, error } = useReviews(media)
  const remove = useDeleteReview(media)
  const [isEditing, setIsEditing] = useState(false)

  function handleDelete() {
    if (window.confirm('Delete your review? This cannot be undone.')) remove.mutate()
  }

  const mine = data?.reviews.find((review) => review.user_id === user?.id)
  const others = data?.reviews.filter((review) => review !== mine) ?? []

  return (
    <section className="mt-10">
      <h2 className="text-xl font-semibold">Reviews</h2>
      <div className="mt-4 space-y-4">
        {!data &&
          (error ? (
            <ErrorMessage>{getErrorMessage(error)}</ErrorMessage>
          ) : (
            <p role="status" className="text-slate-400">
              Loading…
            </p>
          ))}

        {data && isEditing && (
          <ReviewForm
            media={media}
            categories={data.categories}
            review={mine}
            onClose={() => setIsEditing(false)}
          />
        )}
        {data && !isEditing && !mine && (
          <>
            {others.length === 0 && <p className="text-slate-400">No reviews yet.</p>}
            <Button onClick={() => setIsEditing(true)}>Write a review</Button>
          </>
        )}
        {data && !isEditing && mine && (
          <ReviewCard review={mine} categories={data.categories}>
            {remove.isError && <ErrorMessage>{getErrorMessage(remove.error)}</ErrorMessage>}
            <div className="mt-4 flex gap-4 text-sm">
              <button
                type="button"
                onClick={() => setIsEditing(true)}
                className="cursor-pointer text-indigo-300 hover:text-indigo-200"
              >
                Edit your review
              </button>
              <button
                type="button"
                onClick={handleDelete}
                disabled={remove.isPending}
                className="cursor-pointer text-red-300 hover:text-red-200 disabled:opacity-60"
              >
                Delete
              </button>
            </div>
          </ReviewCard>
        )}

        {data &&
          others.map((review) => (
            <ReviewCard key={review.id} review={review} categories={data.categories} />
          ))}
      </div>
    </section>
  )
}

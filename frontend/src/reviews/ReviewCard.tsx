import type { ReactNode } from 'react'
import type { Category, Review } from '../api/reviews'
import { summarise } from './summary'

interface ReviewCardProps {
  review: Review
  categories: Category[]
  /** Buttons for your own review. */
  children?: ReactNode
}

export function ReviewCard({ review, categories, children }: ReviewCardProps) {
  return (
    <article
      aria-label={`Review by ${review.username}`}
      className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 sm:p-6"
    >
      <header className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
        <h3 className="font-semibold">{review.username}</h3>
        <p className="text-sm text-slate-400">{summarise(review)}</p>
        <p className={`text-sm ${review.would_recommend ? 'text-green-300' : 'text-red-300'}`}>
          {review.would_recommend ? 'Recommends this' : "Doesn't recommend this"}
        </p>
      </header>
      <dl className="mt-4 space-y-3">
        {review.watch_reason && (
          <div>
            <dt className="text-sm text-slate-400">What drew them to it:</dt>
            <dd className="mt-1 max-w-prose whitespace-pre-line wrap-break-word text-slate-300">
              {review.watch_reason}
            </dd>
          </div>
        )}
        {categories.map(({ key, label }) => {
          const entry = review.scores[key]
          if (!entry) return null
          return (
            <div key={key}>
              <dt className="inline text-sm text-slate-400">{label}: </dt>
              <dd className="inline font-semibold">{entry.score}</dd>
              {entry.text && (
                <dd className="mt-1 max-w-prose whitespace-pre-line wrap-break-word text-slate-300">
                  {entry.text}
                </dd>
              )}
            </div>
          )
        })}
      </dl>
      {children}
    </article>
  )
}

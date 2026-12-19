import type { ReactNode } from 'react'
import type { MediaRef } from '../api/reviews'
import { useReviews } from '../reviews/hooks'
import { ReviewSection } from '../reviews/ReviewSection'

interface MediaDetailsProps {
  media: MediaRef
  title: string
  originalTitle: string | null
  tagline?: string
  imageUrl: string | null
  description: string
  /** <Fact> elements. */
  facts: ReactNode
  /** <ExternalLink> elements. */
  links: ReactNode
}

/** The body of a details page: picture, facts, description and reviews. */
export function MediaDetails(props: MediaDetailsProps) {
  return (
    <article>
      {props.imageUrl && (
        <img
          src={props.imageUrl}
          alt=""
          className="h-56 w-full rounded-xl object-cover sm:h-80"
        />
      )}
      <h1 className="mt-6 text-3xl font-bold">{props.title}</h1>
      {props.originalTitle && <p className="mt-1 text-slate-400">{props.originalTitle}</p>}
      {props.tagline && <p className="mt-2 text-slate-300 italic">{props.tagline}</p>}

      <dl className="mt-6 grid gap-x-8 gap-y-4 sm:grid-cols-2">{props.facts}</dl>

      {props.description && (
        <section className="mt-8">
          <h2 className="text-xl font-semibold">About</h2>
          <p className="mt-2 max-w-prose whitespace-pre-line text-slate-300">{props.description}</p>
        </section>
      )}

      <p className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-sm">{props.links}</p>

      <ReviewSection media={props.media} />
    </article>
  )
}

/** Uses the same cached request as ReviewSection, so this doesn't fetch anything twice. */
export function OurScore({ media }: { media: MediaRef }) {
  const { data, isError } = useReviews(media)
  if (!data) return isError ? 'Unavailable' : 'Loading…'
  if (data.average_score === null) return 'No reviews yet'
  const count = data.reviews.length
  return `${data.average_score} out of 10 (${count} ${count === 1 ? 'review' : 'reviews'})`
}

export function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-sm text-slate-400">{label}</dt>
      <dd className="mt-0.5">{children}</dd>
    </div>
  )
}

export function ExternalLink({ href, children }: { href: string; children: string }) {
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

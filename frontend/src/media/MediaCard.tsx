import type { ReactNode } from 'react'
import { Link, useLocation } from 'react-router'
import type { BackLink } from './backLink'

interface MediaCardProps {
  to: string
  title: string
  imageUrl: string | null
  released: string | null
  genres: string[]
  score?: ReactNode
  /** Anything else worth showing. */
  children?: ReactNode
}

/** One search result. */
export function MediaCard(props: MediaCardProps) {
  const { pathname, search } = useLocation()
  const backLink: BackLink = { to: `${pathname}${search}`, label: 'Back to search' }
  return (
    <li className="relative overflow-hidden rounded-xl border border-slate-800 bg-slate-900/60 focus-within:border-indigo-400 hover:border-slate-600">
      <div className="aspect-video bg-slate-800">
        {props.imageUrl && (
          <img src={props.imageUrl} alt="" loading="lazy" className="size-full object-cover" />
        )}
      </div>
      <div className="p-4">
        <div className="flex items-start justify-between gap-3">
          <h2 className="font-semibold">
            {/* after:inset-0 stretches the link over the whole card. */}
            <Link
              to={props.to}
              state={backLink}
              className="outline-none after:absolute after:inset-0"
            >
              {props.title}
            </Link>
          </h2>
          {props.score}
        </div>
        <p className="mt-1 text-sm text-slate-400">
          {[props.released?.slice(0, 4), props.genres.slice(0, 3).join(', ')]
            .filter(Boolean)
            .join(' · ')}
        </p>
        {props.children}
      </div>
    </li>
  )
}

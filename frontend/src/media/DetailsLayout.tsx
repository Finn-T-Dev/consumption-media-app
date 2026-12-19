import type { UseQueryResult } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { Link, useLocation } from 'react-router'
import { ApiError, getErrorMessage } from '../api/client'
import { ErrorMessage } from '../components/ErrorMessage'
import { NotFoundPage } from '../pages/NotFoundPage'
import type { BackLink } from './backLink'

interface DetailsLayoutProps<T> {
  query: UseQueryResult<T>
  /** Where to find more of this type of media. */
  searchPage: string
  children: (data: T) => ReactNode
}

/** The parts of a details page that don't depend on the media type: back link, loading, errors. */
export function DetailsLayout<T>({ query, searchPage, children }: DetailsLayoutProps<T>) {
  const location = useLocation()
  // Set by the link that led here; missing if the address was opened directly.
  const backLink = (location.state as BackLink | null) ?? {
    to: searchPage,
    label: 'Back to search',
  }

  // 404: nothing has this ID. 422: the address isn't a number, as in /games/abc.
  if (query.error instanceof ApiError && [404, 422].includes(query.error.status)) {
    return <NotFoundPage />
  }
  return (
    <>
      <Link to={backLink.to} className="text-sm text-indigo-300 hover:text-indigo-200">
        ← {backLink.label}
      </Link>
      <div className="mt-4">
        {query.isPending && (
          <p role="status" className="text-slate-400">
            Loading…
          </p>
        )}
        {query.isError && <ErrorMessage>{getErrorMessage(query.error)}</ErrorMessage>}
        {query.data && children(query.data)}
      </div>
    </>
  )
}

import type { UseQueryResult } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { Link } from 'react-router'
import { getErrorMessage } from '../api/client'
import type { SearchResponse } from '../api/search'
import { ErrorMessage } from '../components/ErrorMessage'
import { withPage } from './searchParams'

interface SearchResultsProps<T> {
  /** What was searched for, such as "game". */
  noun: string
  results: UseQueryResult<SearchResponse<T>>
  params: URLSearchParams
  renderItem: (item: T) => ReactNode
}

export function SearchResults<T>({ results, ...props }: SearchResultsProps<T>) {
  return (
    <>
      {results.isPending && (
        <p role="status" className="text-slate-400">
          Loading…
        </p>
      )}
      {results.isError && <ErrorMessage>{getErrorMessage(results.error)}</ErrorMessage>}
      {results.data && (
        // Dimmed while these are still the previous search's results.
        <div
          aria-busy={results.isPlaceholderData}
          className={results.isPlaceholderData ? 'opacity-50' : ''}
        >
          <ResultsPage data={results.data} {...props} />
        </div>
      )}
    </>
  )
}

interface ResultsPageProps<T> extends Omit<SearchResultsProps<T>, 'results'> {
  data: SearchResponse<T>
}

function ResultsPage<T>({ noun, data, params, renderItem }: ResultsPageProps<T>) {
  const { items, total, page, page_count, has_next } = data
  if (items.length === 0) {
    return <p role="status">No {noun}s found. Try a different search or fewer filters.</p>
  }
  const linkClass = 'rounded-md border border-slate-600 px-4 py-2 hover:border-slate-400'
  return (
    <>
      <p role="status" className="mb-4 text-sm text-slate-400">
        {total.toLocaleString()} {total === 1 ? noun : `${noun}s`}
      </p>
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{items.map(renderItem)}</ul>
      <nav aria-label="Pages" className="mt-8 flex items-center justify-center gap-4 text-sm">
        {page > 1 && (
          <Link to={{ search: withPage(params, page - 1).toString() }} className={linkClass}>
            Previous
          </Link>
        )}
        <span className="text-slate-400">
          Page {page.toLocaleString()} of {page_count.toLocaleString()}
        </span>
        {has_next && (
          <Link to={{ search: withPage(params, page + 1).toString() }} className={linkClass}>
            Next
          </Link>
        )}
      </nav>
    </>
  )
}

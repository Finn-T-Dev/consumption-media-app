import { Link, useSearchParams } from 'react-router'
import { getErrorMessage } from '../api/client'
import type { GameSearchResponse } from '../api/games'
import { ErrorMessage } from '../components/ErrorMessage'
import { GameCard } from '../games/GameCard'
import { useGameSearch } from '../games/hooks'
import { SearchForm } from '../games/SearchForm'
import { cleanSearchParams, withPage } from '../games/searchParams'

export function SearchPage() {
  const [urlParams, setUrlParams] = useSearchParams()
  const params = cleanSearchParams(urlParams)
  const results = useGameSearch(params)

  return (
    <>
      <h1 className="sr-only">Search games</h1>
      <SearchForm params={params} onSearch={setUrlParams} />
      <div className="mt-8">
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
            <Results results={results.data} params={params} />
          </div>
        )}
      </div>
    </>
  )
}

function Results({ results, params }: { results: GameSearchResponse; params: URLSearchParams }) {
  const { items, total, page, page_size, has_next } = results
  if (items.length === 0) {
    return <p role="status">No games found. Try a different search or fewer filters.</p>
  }
  const pageCount = Math.ceil(total / page_size)
  const linkClass = 'rounded-md border border-slate-600 px-4 py-2 hover:border-slate-400'
  return (
    <>
      <p role="status" className="mb-4 text-sm text-slate-400">
        {total.toLocaleString()} {total === 1 ? 'game' : 'games'}
      </p>
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {items.map((game) => (
          <GameCard key={game.id} game={game} />
        ))}
      </ul>
      <nav aria-label="Pages" className="mt-8 flex items-center justify-center gap-4 text-sm">
        {page > 1 && (
          <Link to={{ search: withPage(params, page - 1).toString() }} className={linkClass}>
            Previous
          </Link>
        )}
        <span className="text-slate-400">
          Page {page.toLocaleString()} of {pageCount.toLocaleString()}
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

import { useSearchParams } from 'react-router'
import { GameCard } from '../games/GameCard'
import { useGameFilters, useGameSearch } from '../games/hooks'
import { cleanGameParams } from '../games/searchParams'
import { ANY, toOptions, yearOptions } from '../media/filterOptions'
import { SearchForm, type Filter } from '../media/SearchForm'
import { SearchResults } from '../media/SearchResults'

const YEARS = yearOptions(1970)
const SCORES = [
  ANY,
  ...[90, 80, 70, 60, 50].map((score) => ({ value: score, label: `${score} or more` })),
]
const SORT_ORDERS = [
  { value: '', label: 'Best match' },
  { value: 'popularity', label: 'Most popular' },
  { value: 'metacritic', label: 'Metacritic score' },
  { value: 'newest', label: 'Newest' },
  { value: 'name', label: 'Name' },
]

export function GameSearchPage() {
  const [urlParams, setUrlParams] = useSearchParams()
  const params = cleanGameParams(urlParams)
  const results = useGameSearch(params)
  const { data: choices } = useGameFilters()

  const filters: Filter[] = [
    { name: 'platform', label: 'Platform', options: toOptions(choices?.platforms) },
    { name: 'genre', label: 'Genre', options: toOptions(choices?.genres) },
    { name: 'year_from', label: 'From year', options: YEARS },
    { name: 'year_to', label: 'To year', options: YEARS },
    { name: 'min_metacritic', label: 'Metacritic', options: SCORES },
    { name: 'sort', label: 'Sort by', options: SORT_ORDERS },
  ]
  return (
    <>
      <h1 className="sr-only">Search games</h1>
      <SearchForm
        noun="game"
        params={params}
        filters={filters}
        onSearch={(next) => setUrlParams(cleanGameParams(next))}
      />
      <div className="mt-8">
        <SearchResults
          noun="game"
          results={results}
          params={params}
          renderItem={(game) => <GameCard key={game.id} game={game} />}
        />
      </div>
    </>
  )
}

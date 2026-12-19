import { useSearchParams } from 'react-router'
import { ANY, toOptions, yearOptions } from '../media/filterOptions'
import { SearchForm, type Filter } from '../media/SearchForm'
import { SearchResults } from '../media/SearchResults'
import { useMovieFilters, useMovieSearch } from '../movies/hooks'
import { MovieCard } from '../movies/MovieCard'
import { cleanMovieParams } from '../movies/searchParams'

const YEARS = yearOptions(1900)
const RATINGS = [ANY, ...[8, 7, 6, 5].map((score) => ({ value: score, label: `${score} or more` }))]
const SORT_ORDERS = [
  { value: '', label: 'Most popular' },
  { value: 'rating', label: 'TMDB score' },
  { value: 'newest', label: 'Newest' },
  { value: 'title', label: 'Title' },
]

export function MovieSearchPage() {
  const [urlParams, setUrlParams] = useSearchParams()
  const params = cleanMovieParams(urlParams)
  const results = useMovieSearch(params)
  const { data: choices } = useMovieFilters()

  const filters: Filter[] = [
    { name: 'genre', label: 'Genre', options: toOptions(choices?.genres) },
    { name: 'year_from', label: 'From year', options: YEARS },
    { name: 'year_to', label: 'To year', options: YEARS },
    { name: 'min_rating', label: 'TMDB score', options: RATINGS },
    { name: 'sort', label: 'Sort by', options: SORT_ORDERS },
  ]
  return (
    <>
      <h1 className="sr-only">Search movies</h1>
      <SearchForm
        noun="movie"
        params={params}
        filters={filters}
        filtersNeedNoText
        onSearch={(next) => setUrlParams(cleanMovieParams(next))}
      />
      <div className="mt-8">
        <SearchResults
          noun="movie"
          results={results}
          params={params}
          renderItem={(movie) => <MovieCard key={movie.id} movie={movie} />}
        />
      </div>
    </>
  )
}

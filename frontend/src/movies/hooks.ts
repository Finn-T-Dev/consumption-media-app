import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { getMovie, getMovieFilters, searchMovies } from '../api/movies'

const MINUTE = 60_000

// Movie data rarely changes, so reuse answers for a while.

export function useMovieSearch(params: URLSearchParams) {
  return useQuery({
    queryKey: ['movies', 'search', params.toString()],
    queryFn: () => searchMovies(params),
    staleTime: 10 * MINUTE,
    // Keep showing the old results while new ones load, instead of flashing an empty page.
    placeholderData: keepPreviousData,
  })
}

export function useMovie(id: string) {
  return useQuery({
    queryKey: ['movies', 'details', id],
    queryFn: () => getMovie(id),
    staleTime: 60 * MINUTE,
  })
}

export function useMovieFilters() {
  return useQuery({
    queryKey: ['movies', 'filters'],
    queryFn: getMovieFilters,
    staleTime: Infinity,
  })
}

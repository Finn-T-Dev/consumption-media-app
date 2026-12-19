import { request } from './client'
import { searchPath, type FilterOption, type SearchResponse } from './search'

/* These mirror backend/app/schemas/movies.py. */

export interface MovieSummary {
  id: number
  title: string
  released: string | null
  image_url: string | null
  genres: string[]
  tmdb_rating: number | null
  tmdb_rating_count: number
}

export interface MovieDetails extends MovieSummary {
  original_title: string | null
  tagline: string
  description: string
  website: string | null
  directors: string[]
  cast: string[]
  runtime_minutes: number | null
  tmdb_url: string
}

export interface MovieFilterOptions {
  genres: FilterOption[]
}

/** `params` uses the names that GET /api/v1/movies accepts. "query" can't be combined with filters. */
export const searchMovies = (params: URLSearchParams) =>
  request<SearchResponse<MovieSummary>>(searchPath('/movies', params))

export const getMovieFilters = () => request<MovieFilterOptions>('/movies/filters')

export const getMovie = (id: string) => request<MovieDetails>(`/movies/${encodeURIComponent(id)}`)

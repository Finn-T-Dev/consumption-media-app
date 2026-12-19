import { cleanSearchParams } from '../media/searchParams'

const FILTER_NAMES = ['genre', 'year_from', 'year_to', 'min_rating', 'sort'] as const

/** TMDB can search by text or apply filters, but not both, so text wins. */
export const cleanMovieParams = (params: URLSearchParams) =>
  cleanSearchParams(params, params.get('query')?.trim() ? ['query'] : FILTER_NAMES)

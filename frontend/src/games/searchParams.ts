import { cleanSearchParams } from '../media/searchParams'

const NAMES = [
  'query',
  'platform',
  'genre',
  'year_from',
  'year_to',
  'min_metacritic',
  'sort',
] as const

export const cleanGameParams = (params: URLSearchParams) => cleanSearchParams(params, NAMES)

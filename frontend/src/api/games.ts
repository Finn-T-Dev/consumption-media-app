import { request } from './client'
import { searchPath, type FilterOption, type SearchResponse } from './search'

/* These mirror backend/app/schemas/games.py. */

export interface GameSummary {
  id: number
  name: string
  released: string | null
  image_url: string | null
  platforms: string[]
  genres: string[]
  metacritic: number | null
}

export interface GameDetails extends GameSummary {
  original_name: string | null
  description: string
  website: string | null
  developers: string[]
  publishers: string[]
  rawg_rating: number | null
  rawg_rating_count: number
  rawg_url: string
}

export interface GameFilters {
  platforms: FilterOption[]
  genres: FilterOption[]
}

/** `params` uses the names that GET /api/v1/games accepts (query, platform, sort, page...). */
export const searchGames = (params: URLSearchParams) =>
  request<SearchResponse<GameSummary>>(searchPath('/games', params))

export const getGameFilters = () => request<GameFilters>('/games/filters')

export const getGame = (id: string) => request<GameDetails>(`/games/${encodeURIComponent(id)}`)

import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { getGame, getGameFilters, searchGames } from '../api/games'

const MINUTE = 60_000

// Game data rarely changes and RAWG limits monthly requests, so reuse answers for a while.

export function useGameSearch(params: URLSearchParams) {
  return useQuery({
    queryKey: ['games', 'search', params.toString()],
    queryFn: () => searchGames(params),
    staleTime: 10 * MINUTE,
    // Keep showing the old results while new ones load, instead of flashing an empty page.
    placeholderData: keepPreviousData,
  })
}

export function useGame(id: string) {
  return useQuery({
    queryKey: ['games', 'details', id],
    queryFn: () => getGame(id),
    staleTime: 60 * MINUTE,
  })
}

export function useGameFilters() {
  return useQuery({
    queryKey: ['games', 'filters'],
    queryFn: getGameFilters,
    staleTime: Infinity,
  })
}

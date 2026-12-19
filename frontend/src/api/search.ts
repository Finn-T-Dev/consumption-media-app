/* These mirror backend/app/schemas/search.py. */

export interface SearchResponse<T> {
  items: T[]
  total: number
  page: number
  page_count: number
  has_next: boolean
}

export interface FilterOption {
  id: number
  name: string
}

/** "/games" and the search's parameters → "/games?query=zelda" */
export function searchPath(path: string, params: URLSearchParams): string {
  const queryString = params.toString()
  return queryString ? `${path}?${queryString}` : path
}

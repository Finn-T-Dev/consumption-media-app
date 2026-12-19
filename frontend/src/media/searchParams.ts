/*
 * A search lives in the page's URL, such as /?query=zelda&platform=7&page=2. That makes
 * the back button, refreshing and sharing a link work without any extra code.
 * The names match the backend's query parameters, so they can be passed straight on.
 */

/** Keep only the parameters in `names` (and the page), in that order, and drop empty ones. */
export function cleanSearchParams(
  params: URLSearchParams,
  names: readonly string[],
): URLSearchParams {
  const cleaned = new URLSearchParams()
  for (const name of [...names, 'page']) {
    const value = params.get(name)?.trim()
    if (value) cleaned.set(name, value)
  }
  return cleaned
}

/** The same search, on a different page. Page 1 is the default, so it isn't written out. */
export function withPage(params: URLSearchParams, page: number): URLSearchParams {
  const next = new URLSearchParams(params)
  if (page > 1) next.set('page', String(page))
  else next.delete('page')
  return next
}

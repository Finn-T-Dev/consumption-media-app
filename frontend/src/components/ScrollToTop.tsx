import { useEffect } from 'react'
import { NavigationType, useLocation, useNavigationType } from 'react-router'

/**
 * Changing page in a single-page app keeps the old scroll position, so start at the top.
 * Back and forward (POP) are left alone: there the browser restores where you were.
 */
export function ScrollToTop() {
  const { pathname, search } = useLocation()
  const navigationType = useNavigationType()
  const page = new URLSearchParams(search).get('page')

  useEffect(() => {
    if (navigationType !== NavigationType.Pop) window.scrollTo(0, 0)
  }, [pathname, page, navigationType])

  return null
}

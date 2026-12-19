import type { Review } from '../api/reviews'
import { formatDay } from '../media/format'

/** "17 December 2026 · 40 hours played", with whichever details this type of media has. */
export function summarise(
  review: Pick<Review, 'updated_at' | 'hours_played' | 'first_watch'>,
): string {
  const parts = [formatDay(review.updated_at)]
  if (review.hours_played !== null) {
    parts.push(`${review.hours_played.toLocaleString()} hours played`)
  }
  if (review.first_watch !== null) parts.push(review.first_watch ? 'First watch' : 'Rewatch')
  return parts.join(' · ')
}

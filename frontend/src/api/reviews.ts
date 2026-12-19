import { request } from './client'

/* These mirror backend/app/schemas/reviews.py. */

export type MediaType = 'game' | 'movie'

/** Something that can be reviewed. */
export interface MediaRef {
  type: MediaType
  id: number | string
}

/** Where each type lives, in both the API and the site's own addresses. */
const SECTIONS: Record<MediaType, string> = { game: '/games', movie: '/movies' }

export const mediaPath = ({ type, id }: MediaRef) => `${SECTIONS[type]}/${id}`

export interface CategoryScore {
  score: number
  text: string
}

interface ReviewBase {
  would_recommend: boolean
  /** By category key, such as "gameplay". Must include every category. */
  scores: Record<string, CategoryScore>
}

/** The fields that only some media types have. */
export interface GameExtras {
  hours_played: number | null
}
export interface MovieExtras {
  first_watch: boolean
  watch_reason: string
}

export type ReviewRequest = ReviewBase & (GameExtras | MovieExtras)

export interface Review extends ReviewBase {
  id: number
  user_id: number
  username: string
  // These are null when they don't apply to this type of media.
  hours_played: number | null
  first_watch: boolean | null
  watch_reason: string | null
  created_at: string
  updated_at: string
}

export interface Category {
  key: string
  label: string
}

export interface ReviewList {
  categories: Category[]
  average_score: number | null
  reviews: Review[]
}

export interface MyReview {
  media_type: MediaType
  media_id: string
  title: string
  image_url: string | null
  overall_score: number
  would_recommend: boolean
  hours_played: number | null
  first_watch: boolean | null
  updated_at: string
}

export const getMyReviews = () => request<MyReview[]>('/my-reviews')

export const getReviews = (media: MediaRef) => request<ReviewList>(`${mediaPath(media)}/reviews`)

/** Creates your review of the item, or replaces the one you already wrote. */
export const saveReview = (media: MediaRef, body: ReviewRequest) =>
  request<Review>(`${mediaPath(media)}/review`, { method: 'PUT', body })

export const deleteReview = (media: MediaRef) =>
  request<void>(`${mediaPath(media)}/review`, { method: 'DELETE' })

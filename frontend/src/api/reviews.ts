import { request } from './client'

/* These mirror backend/app/schemas/reviews.py. */

export interface CategoryScore {
  score: number
  text: string
}

export interface ReviewRequest {
  would_recommend: boolean
  hours_played: number | null
  /** By category key, such as "gameplay". Must include every category. */
  scores: Record<string, CategoryScore>
}

export interface Review extends ReviewRequest {
  id: number
  user_id: number
  username: string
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

export const getGameReviews = (gameId: number) => request<ReviewList>(`/games/${gameId}/reviews`)

/** Creates your review of the game, or replaces the one you already wrote. */
export const saveGameReview = (gameId: number, body: ReviewRequest) =>
  request<Review>(`/games/${gameId}/review`, { method: 'PUT', body })

export const deleteGameReview = (gameId: number) =>
  request<void>(`/games/${gameId}/review`, { method: 'DELETE' })

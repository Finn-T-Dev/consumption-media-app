import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  deleteGameReview,
  getGameReviews,
  getMyReviews,
  saveGameReview,
  type ReviewRequest,
} from '../api/reviews'

// Every key starts with this, so one call can mark all lists of reviews as out of date.
const ALL_REVIEWS = ['reviews']

export function useGameReviews(gameId: number) {
  return useQuery({
    queryKey: [...ALL_REVIEWS, 'game', gameId],
    queryFn: () => getGameReviews(gameId),
  })
}

export function useMyReviews() {
  return useQuery({ queryKey: [...ALL_REVIEWS, 'mine'], queryFn: getMyReviews })
}

// After a change, fetch the list again rather than patching our copy: the server works out
// the new average, and may have other people's new reviews too.

export function useSaveReview(gameId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: ReviewRequest) => saveGameReview(gameId, body),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ALL_REVIEWS }),
  })
}

export function useDeleteReview(gameId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => deleteGameReview(gameId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ALL_REVIEWS }),
  })
}

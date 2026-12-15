import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  deleteGameReview,
  getGameReviews,
  saveGameReview,
  type ReviewRequest,
} from '../api/reviews'

const reviewsKey = (gameId: number) => ['reviews', 'game', gameId]

export function useGameReviews(gameId: number) {
  return useQuery({ queryKey: reviewsKey(gameId), queryFn: () => getGameReviews(gameId) })
}

// After a change, fetch the list again rather than patching our copy: the server works out
// the new average, and may have other people's new reviews too.

export function useSaveReview(gameId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: ReviewRequest) => saveGameReview(gameId, body),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: reviewsKey(gameId) }),
  })
}

export function useDeleteReview(gameId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => deleteGameReview(gameId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: reviewsKey(gameId) }),
  })
}

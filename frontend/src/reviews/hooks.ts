import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  deleteReview,
  getMyReviews,
  getReviews,
  saveReview,
  type MediaRef,
  type ReviewRequest,
} from '../api/reviews'

// Every key starts with this, so one call can mark all lists of reviews as out of date.
const ALL_REVIEWS = ['reviews']

export function useReviews(media: MediaRef) {
  return useQuery({
    queryKey: [...ALL_REVIEWS, media.type, media.id],
    queryFn: () => getReviews(media),
  })
}

export function useMyReviews() {
  return useQuery({ queryKey: [...ALL_REVIEWS, 'mine'], queryFn: getMyReviews })
}

// After a change, fetch the list again rather than patching our copy: the server works out
// the new average, and may have other people's new reviews too.

export function useSaveReview(media: MediaRef) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: ReviewRequest) => saveReview(media, body),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ALL_REVIEWS }),
  })
}

export function useDeleteReview(media: MediaRef) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => deleteReview(media),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ALL_REVIEWS }),
  })
}

import { MutationCache, QueryCache, QueryClient, queryOptions } from '@tanstack/react-query'
import { getMe, type User } from '../api/auth'
import { ApiError } from '../api/client'

/** The logged-in user, or null if nobody is logged in. */
export const currentUserQuery = queryOptions({
  queryKey: ['current-user'],
  queryFn: async (): Promise<User | null> => {
    try {
      return await getMe()
    } catch (error) {
      // "Not logged in" is a normal answer to this question, not a failure.
      if (error instanceof ApiError && error.status === 401) return null
      throw error
    }
  },
  staleTime: 60_000,
})

/** Record who is logged in now, and forget data cached for whoever was before. */
export async function setCurrentUser(queryClient: QueryClient, user: User | null): Promise<void> {
  // A "who am I?" request already on its way could otherwise overwrite this with an old answer.
  await queryClient.cancelQueries({ queryKey: currentUserQuery.queryKey })
  queryClient.removeQueries({
    predicate: (query) => query.queryKey[0] !== currentUserQuery.queryKey[0],
  })
  queryClient.setQueryData(currentUserQuery.queryKey, user)
}

export function createQueryClient(): QueryClient {
  // Any request can discover that the session has ended, so handle it here once.
  // The route guards then notice the change and redirect.
  function handleError(error: Error): void {
    if (!(error instanceof ApiError)) return
    if (error.code === 'not_authenticated') {
      void setCurrentUser(queryClient, null)
    } else if (error.code === 'password_change_required') {
      void queryClient.invalidateQueries({ queryKey: currentUserQuery.queryKey })
    }
  }

  const queryClient: QueryClient = new QueryClient({
    queryCache: new QueryCache({ onError: handleError }),
    mutationCache: new MutationCache({ onError: handleError }),
    defaultOptions: {
      queries: {
        // Retrying helps with a brief outage, but a 4xx will fail the same way every time.
        retry: (failureCount, error) => {
          const isClientError =
            error instanceof ApiError && error.status >= 400 && error.status < 500
          return !isClientError && failureCount < 2
        },
      },
    },
  })
  return queryClient
}

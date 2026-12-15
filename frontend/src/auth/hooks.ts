import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { changePassword, login, logout } from '../api/auth'
import { currentUserQuery, setCurrentUser } from './session'

export function useCurrentUser() {
  return useQuery(currentUserQuery)
}

export function useLogin() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: login,
    onSuccess: (user) => setCurrentUser(queryClient, user),
  })
}

export function useLogout() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: logout,
    onSuccess: () => setCurrentUser(queryClient, null),
  })
}

export function useChangePassword() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: changePassword,
    onSuccess: (user) => setCurrentUser(queryClient, user),
  })
}

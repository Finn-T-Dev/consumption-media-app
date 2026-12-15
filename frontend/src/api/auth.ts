import { request } from './client'

/** Mirrors UserResponse in backend/app/schemas/auth.py. */
export interface User {
  id: number
  username: string
  email: string
  is_admin: boolean
  must_change_password: boolean
}

export interface LoginRequest {
  username: string
  password: string
}

export interface ChangePasswordRequest {
  current_password: string
  new_password: string
}

export const getMe = () => request<User>('/auth/me')

export const login = (body: LoginRequest) =>
  request<User>('/auth/login', { method: 'POST', body })

export const logout = () => request<void>('/auth/logout', { method: 'POST' })

export const changePassword = (body: ChangePasswordRequest) =>
  request<User>('/auth/change-password', { method: 'POST', body })

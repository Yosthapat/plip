import type { AuthConfig, User } from '@/types/user'
import { jsonBody, request } from './client'

export function getAuthConfig(): Promise<AuthConfig> {
  return request<AuthConfig>('/auth/config')
}

export function getMe(): Promise<User> {
  return request<User>('/me')
}

export function signInWithGoogle(credential: string): Promise<User> {
  return request<User>('/auth/google', { method: 'POST', ...jsonBody({ credential }) })
}

export function devSignIn(email: string, displayName: string | null): Promise<User> {
  return request<User>('/auth/dev-login', {
    method: 'POST',
    ...jsonBody({ email, display_name: displayName }),
  })
}

export function signOut(): Promise<void> {
  return request<void>('/auth/logout', { method: 'POST' })
}

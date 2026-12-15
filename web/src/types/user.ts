/** Mirrors app/auth/handler.py. */
export interface User {
  id: string
  display_name: string
  email: string
  avatar_color: string
  initial: string
}

export interface AuthConfig {
  google_client_id: string | null
  dev_login: boolean
}

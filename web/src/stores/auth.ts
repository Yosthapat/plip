import { defineStore } from 'pinia'
import { ref } from 'vue'
import { ApiError } from '@/api/client'
import * as authApi from '@/api/auth'
import type { AuthConfig, User } from '@/types/user'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const loaded = ref(false)
  const config = ref<AuthConfig | null>(null)

  /** Find out who is signed in. Safe to call many times; only the first call hits the API. */
  async function load(): Promise<User | null> {
    if (loaded.value) return user.value
    try {
      user.value = await authApi.getMe()
    } catch (error) {
      if (!(error instanceof ApiError && error.code === 'unauthorized')) throw error
      user.value = null
    }
    loaded.value = true
    return user.value
  }

  async function loadConfig(): Promise<AuthConfig> {
    config.value ??= await authApi.getAuthConfig()
    return config.value
  }

  function setUser(next: User): void {
    user.value = next
    loaded.value = true
  }

  async function signOut(): Promise<void> {
    await authApi.signOut()
    window.google?.accounts.id.disableAutoSelect()
    user.value = null
  }

  return { user, loaded, config, load, loadConfig, setUser, signOut }
})

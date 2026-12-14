import { defineStore } from 'pinia'
import { ref } from 'vue'

const TOAST_MS = 1800

export const useToastStore = defineStore('toast', () => {
  const message = ref<string | null>(null)
  let timer: ReturnType<typeof setTimeout> | undefined

  function show(text: string): void {
    message.value = text
    clearTimeout(timer)
    timer = setTimeout(() => {
      message.value = null
    }, TOAST_MS)
  }

  return { message, show }
})

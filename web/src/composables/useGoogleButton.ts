import { ref, watch, type Ref } from 'vue'

const GIS_SRC = 'https://accounts.google.com/gsi/client'
let scriptPromise: Promise<void> | null = null

function loadGoogleScript(): Promise<void> {
  if (window.google?.accounts) return Promise.resolve()
  scriptPromise ??= new Promise<void>((resolve, reject) => {
    const script = document.createElement('script')
    script.src = GIS_SRC
    script.async = true
    script.defer = true
    script.onload = () => resolve()
    script.onerror = () => {
      scriptPromise = null
      reject(new Error('Could not load Google sign-in.'))
    }
    document.head.appendChild(script)
  })
  return scriptPromise
}

/**
 * Renders Google's "Continue with Google" button into `target`.
 * `onCredential` gets the ID token to send to POST /auth/google.
 */
export function useGoogleButton(
  target: Ref<HTMLElement | null>,
  clientId: Ref<string | null>,
  onCredential: (credential: string) => void,
): { failed: Ref<boolean> } {
  const failed = ref(false)
  let rendered = false

  async function render(): Promise<void> {
    if (rendered || !clientId.value || !target.value) return
    rendered = true
    try {
      await loadGoogleScript()
    } catch {
      failed.value = true
      return
    }
    const gis = window.google?.accounts.id
    if (!gis || !target.value) {
      failed.value = true
      return
    }
    gis.initialize({
      client_id: clientId.value,
      callback: (response) => onCredential(response.credential),
      ux_mode: 'popup',
    })
    gis.renderButton(target.value, {
      type: 'standard',
      theme: 'filled_black',
      shape: 'pill',
      size: 'large',
      text: 'continue_with',
      logo_alignment: 'center',
      width: Math.min(target.value.clientWidth || 350, 400),
    })
  }

  watch([target, clientId], () => void render(), { immediate: true })

  return { failed }
}

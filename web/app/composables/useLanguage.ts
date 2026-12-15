import { LANGUAGES, isLanguage, pickLanguage, type Language } from '~/utils/language'

const STORAGE_KEY = 'xmas-lang'

/** Language detection and choice, per device (R19). English is the fallback. */
export function useLanguage() {
  const i18n = useNuxtApp().$i18n
  const locale = computed(() => i18n.locale.value as Language)

  function apply(next: Language) {
    if (import.meta.client) document.documentElement.setAttribute('lang', next)
    return i18n.setLocale(next)
  }

  async function init() {
    let stored: string | null = null
    try {
      stored = localStorage.getItem(STORAGE_KEY)
    } catch {
      /* storage blocked */
    }
    if (isLanguage(stored)) return apply(stored)
    const browser = navigator.languages?.length ? navigator.languages : [navigator.language ?? '']
    return apply(pickLanguage(browser))
  }

  async function set(next: Language) {
    if (!isLanguage(next)) return
    await apply(next)
    try {
      localStorage.setItem(STORAGE_KEY, next)
    } catch {
      /* the language still applies for this visit */
    }
  }

  return { locale, languages: LANGUAGES, init, set }
}

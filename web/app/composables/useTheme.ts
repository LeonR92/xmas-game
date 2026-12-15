import { DEFAULT_THEME, THEMES, isTheme, type Theme } from '~/utils/themes'

const STORAGE_KEY = 'xmas-theme'

/** The theme of this device only. Two players in one room can use different themes (R18). */
export function useTheme() {
  const theme = useState<Theme>('theme', () => DEFAULT_THEME)

  function apply(next: Theme) {
    theme.value = next
    if (import.meta.client) document.documentElement.setAttribute('data-theme', next)
  }

  function init() {
    let stored: string | null = null
    try {
      stored = localStorage.getItem(STORAGE_KEY)
    } catch {
      /* storage blocked */
    }
    apply(isTheme(stored) ? stored : DEFAULT_THEME)
  }

  function set(next: Theme) {
    if (!isTheme(next)) return
    apply(next)
    try {
      localStorage.setItem(STORAGE_KEY, next)
    } catch {
      /* the theme still applies for this visit */
    }
  }

  return { theme, themes: THEMES, init, set }
}

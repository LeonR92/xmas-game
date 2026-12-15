import de from './locales/de.json'
import en from './locales/en.json'
import hu from './locales/hu.json'

// All three languages are small, so they ship in the main bundle: no extra request, the language
// switches at once, and the game also works while the network is down (R2, offline state).
export default defineI18nConfig(() => ({
  legacy: false,
  fallbackLocale: 'en',
  messages: { de, en, hu },
}))

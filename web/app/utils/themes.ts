export const THEMES = ['bordeaux', 'pine', 'candy', 'neon'] as const
export type Theme = (typeof THEMES)[number]
export const DEFAULT_THEME: Theme = 'bordeaux'

export function isTheme(value: unknown): value is Theme {
  return typeof value === 'string' && (THEMES as readonly string[]).includes(value)
}

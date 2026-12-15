import type { SquareKind } from '~/types/game'

/**
 * One Heroicon, one token color and one text label (i18n key) per category.
 * Color is never the only signal. Class names are written out so Tailwind finds them.
 */
export interface CategoryStyle {
  icon: string
  text: string
  border: string
}

export const CATEGORY_STYLE: Record<SquareKind, CategoryStyle> = {
  artist: { icon: 'i-heroicons-microphone', text: 'text-secondary', border: 'border-secondary' },
  title: { icon: 'i-heroicons-musical-note', text: 'text-accent', border: 'border-accent' },
  year: { icon: 'i-heroicons-calendar-days', text: 'text-success', border: 'border-success' },
  intro_sprint: { icon: 'i-heroicons-bolt', text: 'text-danger', border: 'border-danger' },
  christmas_bonus: { icon: 'i-heroicons-sparkles', text: 'text-primary', border: 'border-primary' },
  blizzard: { icon: 'i-heroicons-cloud', text: 'text-ink', border: 'border-ink' },
  gift_box: { icon: 'i-heroicons-gift', text: 'text-ink-muted', border: 'border-ink-muted' },
  start: { icon: 'i-heroicons-flag', text: 'text-ink', border: 'border-ink' },
  tree: { icon: 'i-heroicons-star', text: 'text-secondary', border: 'border-secondary' },
}

export const LEGEND_CATEGORIES = [
  'artist',
  'title',
  'year',
  'intro_sprint',
  'christmas_bonus',
  'blizzard',
  'gift_box',
] as const

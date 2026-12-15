import type { SquareKind } from '~/types/game'

/**
 * One Heroicon, one token color and one text label (i18n key) per square kind.
 * Color is never the only signal. Class names are written out so Tailwind finds them.
 */
export interface CategoryStyle {
  icon: string
  text: string
  border: string
}

export const CATEGORY_STYLE: Record<SquareKind, CategoryStyle> = {
  song: { icon: 'i-heroicons-musical-note', text: 'text-accent', border: 'border-accent' },
  christmas_bonus: { icon: 'i-heroicons-sparkles', text: 'text-primary', border: 'border-primary' },
  gift_box: { icon: 'i-heroicons-gift', text: 'text-ink-muted', border: 'border-ink-muted' },
  start: { icon: 'i-heroicons-flag', text: 'text-ink', border: 'border-ink' },
  tree: { icon: 'i-heroicons-star', text: 'text-secondary', border: 'border-secondary' },
}

export const LEGEND_CATEGORIES = ['song', 'christmas_bonus', 'gift_box'] as const

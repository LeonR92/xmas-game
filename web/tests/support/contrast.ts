/** Contrast helpers for the theme token test (WCAG 2.2 relative luminance). */

export type Tokens = Record<string, string>

export interface Pair {
  fg: string
  bg: string
  /** 4.5 for normal text, 3 for large text, icons, borders and focus indicators. */
  min: 3 | 4.5
  use: string
}

function channel(value: number): number {
  const c = value / 255
  return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
}

export function luminance(hex: string): number {
  const m = /^#([0-9a-f]{6})$/i.exec(hex.trim())
  if (!m) throw new Error(`Not a 6 digit hex color: ${hex}`)
  const n = Number.parseInt(m[1]!, 16)
  return 0.2126 * channel((n >> 16) & 255) + 0.7152 * channel((n >> 8) & 255) + 0.0722 * channel(n & 255)
}

export function contrastRatio(a: string, b: string): number {
  const x = luminance(a)
  const y = luminance(b)
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05)
}

/** Reads every `:root[data-theme='x'] { --name: value }` block. Values may be var() references. */
export function parseThemes(css: string): Record<string, Tokens> {
  const themes: Record<string, Tokens> = {}
  const block = /:root\[data-theme=['"]([a-z]+)['"]\]\s*\{([^}]*)\}/g
  for (const match of css.matchAll(block)) {
    const tokens = (themes[match[1]!] ??= {})
    for (const decl of match[2]!.matchAll(/--([a-z0-9-]+)\s*:\s*([^;]+);/g)) {
      tokens[decl[1]!] = decl[2]!.trim()
    }
  }
  return themes
}

export function resolveToken(tokens: Tokens, name: string, depth = 0): string {
  const value = tokens[name]
  if (value === undefined) throw new Error(`Token --${name} is not defined`)
  const ref = /^var\(--([a-z0-9-]+)\)$/.exec(value)
  if (!ref) return value
  if (depth > 5) throw new Error(`Token --${name} loops`)
  return resolveToken(tokens, ref[1]!, depth + 1)
}

export interface Failure {
  fg: string
  bg: string
  ratio: number
  min: number
  use: string
}

export function checkPairs(tokens: Tokens, pairs: Pair[]): Failure[] {
  const failures: Failure[] = []
  for (const pair of pairs) {
    const ratio = contrastRatio(resolveToken(tokens, pair.fg), resolveToken(tokens, pair.bg))
    if (ratio < pair.min) failures.push({ ...pair, ratio })
  }
  return failures
}

/**
 * Every text and control pair the game uses. A theme must pass all of them.
 * "ui-*" tokens are the Nuxt UI semantic variables that themes.css points at the palette shades.
 */
export const PAIRS: Pair[] = [
  ...(['surface', 'surface-raised'] as const).flatMap((bg): Pair[] => [
    { fg: 'ink', bg, min: 4.5, use: 'body text' },
    { fg: 'ink-muted', bg, min: 4.5, use: 'secondary text' },
    { fg: 'accent', bg, min: 4.5, use: 'accent text and icons' },
    { fg: 'success', bg, min: 4.5, use: 'success text' },
    { fg: 'danger', bg, min: 4.5, use: 'danger text' },
    { fg: 'ui-primary', bg, min: 4.5, use: 'primary colored text and icons' },
    { fg: 'ui-secondary', bg, min: 4.5, use: 'secondary colored text and icons' },
    { fg: 'focus', bg, min: 3, use: 'focus indicator' },
    { fg: 'ui-border-accented', bg, min: 3, use: 'control border' },
  ]),
  // Board art: the category colors and the ink outline must stand out from the ground and the road (A2).
  ...(['ground', 'road'] as const).flatMap((bg): Pair[] =>
    (['ink', 'ink-muted', 'accent', 'success', 'danger', 'ui-primary', 'ui-secondary'] as const).map(
      (fg): Pair => ({ fg, bg, min: 3, use: `board piece, border or icon on the ${bg}` }),
    ),
  ),
  { fg: 'surface', bg: 'ui-secondary', min: 4.5, use: 'text on a solid secondary button' },
  { fg: 'surface', bg: 'ui-primary', min: 4.5, use: 'text on a solid primary button' },
  { fg: 'surface', bg: 'ink', min: 4.5, use: 'text on inverted chips' },
  { fg: 'surface', bg: 'danger', min: 4.5, use: 'text on a danger button' },
]

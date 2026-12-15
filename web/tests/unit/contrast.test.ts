import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { PAIRS, checkPairs, contrastRatio, luminance, parseThemes, resolveToken } from '../support/contrast'

const css = readFileSync(new URL('../../app/assets/css/themes.css', import.meta.url), 'utf8')
const themes = parseThemes(css)
const REQUIRED = [
  ...Array.from({ length: 11 }, (_, i) => `primary-${[50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950][i]}`),
  ...Array.from({ length: 11 }, (_, i) => `secondary-${[50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950][i]}`),
  'accent', 'surface', 'surface-raised', 'ink', 'ink-muted', 'success', 'danger', 'focus', 'ground', 'road', 'road-edge', 'snow', 'roof',
]

describe('theme tokens (T55)', () => {
  it('defines exactly the four themes', () => {
    expect(Object.keys(themes).sort()).toEqual(['bordeaux', 'candy', 'neon', 'pine'])
  })

  it.each(['bordeaux', 'pine', 'candy', 'neon'])('%s defines every token', (name) => {
    const tokens = themes[name] ?? {}
    expect(REQUIRED.filter((token) => !(token in tokens))).toEqual([])
  })

  it.each(['bordeaux', 'pine', 'candy', 'neon'])('%s meets WCAG 2.2 AA for every pair', (name) => {
    const failures = checkPairs(themes[name] ?? {}, PAIRS)
    expect(failures.map((f) => `${f.use}: ${f.fg} on ${f.bg} = ${f.ratio.toFixed(2)} (needs ${f.min})`)).toEqual([])
  })

  it('has a light snow ground in the Candy Cane theme (A2)', () => {
    const t = themes.candy ?? {}
    expect(luminance(resolveToken(t, 'ground'))).toBeGreaterThan(0.8)
    expect(luminance(resolveToken(t, 'road'))).toBeGreaterThan(0.45)
  })

  it('computes known ratios', () => {
    expect(contrastRatio('#000000', '#ffffff')).toBeCloseTo(21, 1)
    expect(contrastRatio('#767676', '#ffffff')).toBeCloseTo(4.54, 2)
  })

  it('rejects a control pair at 4.49:1', () => {
    const control = { ink: '#70787e', surface: '#ffffff' }
    const ratio = contrastRatio(control.ink, control.surface)
    expect(ratio).toBeGreaterThan(4.489)
    expect(ratio).toBeLessThan(4.491)
    const failures = checkPairs(control, [{ fg: 'ink', bg: 'surface', min: 4.5, use: 'control' }])
    expect(failures).toHaveLength(1)
  })
})

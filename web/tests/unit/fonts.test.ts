import { existsSync, readFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { parseThemes } from '../support/contrast'
import { woff2CodePoints } from '../support/woff2'

const root = new URL('../../', import.meta.url).pathname
const themesCss = readFileSync(join(root, 'app/assets/css/themes.css'), 'utf8')
const mainCss = readFileSync(join(root, 'app/assets/css/main.css'), 'utf8')
const themes = parseThemes(themesCss)

const GLYPHS = 'őűŐŰäöüßéáí'
const LATIN_EXT_ONLY = 'őűŐŰ'
const codes = (text: string) => [...text].map((c) => c.codePointAt(0)!)

/** The first family of a `--font-display` value, for example `"Playfair Display", Georgia, serif`. */
function displayFamily(theme: string): string {
  const value = themes[theme]?.['font-display']
  if (!value) throw new Error(`${theme} sets no --font-display`)
  return /^"([^"]+)"/.exec(value)![1]!
}

const imports = [...mainCss.matchAll(/@import\s+"(@fontsource[^"]+)";/g)].map((m) => m[1]!)

function cssFor(family: string, subset: 'latin' | 'latin-ext') {
  const id = family.toLowerCase().replaceAll(' ', '-')
  const spec = imports.find((i) => i.startsWith(`@fontsource/${id}/${subset}-`))
  return spec ? { spec, path: join(root, 'node_modules', spec) } : null
}

function woff2Files(cssPath: string): string[] {
  const css = readFileSync(cssPath, 'utf8')
  return [...css.matchAll(/url\(([^)]+\.woff2)\)/g)].map((m) => resolve(dirname(cssPath), m[1]!.replace(/['"]/g, '')))
}

describe('theme display fonts (A4, D32)', () => {
  it.each(['bordeaux', 'pine', 'candy', 'neon'])('%s sets its own display font', (theme) => {
    expect(displayFamily(theme)).toBeTruthy()
  })

  it('uses a different display font in each theme', () => {
    const families = ['bordeaux', 'pine', 'candy', 'neon'].map(displayFamily)
    expect(new Set(families).size).toBe(4)
    expect(families).toEqual(['Berkshire Swash', 'Playfair Display', 'Baloo 2', 'Righteous'])
  })

  it('keeps Nunito for the body and Press Start 2P for the retro numbers', () => {
    expect(mainCss).toMatch(/--font-sans:\s*"Nunito Variable"/)
    expect(mainCss).toMatch(/--font-retro:\s*"Press Start 2P"/)
  })
})

describe.each(['bordeaux', 'pine', 'candy', 'neon'])('the %s display font files (T101, T102)', (theme) => {
  const family = displayFamily(theme)

  it('is imported with the latin and latin-ext subsets, from a package', () => {
    expect(cssFor(family, 'latin'), `${family} latin`).not.toBeNull()
    expect(cssFor(family, 'latin-ext'), `${family} latin-ext`).not.toBeNull()
  })

  it('is self-hosted WOFF2 with font-display swap and no remote URL (T102)', () => {
    for (const subset of ['latin', 'latin-ext'] as const) {
      const css = cssFor(family, subset)!
      expect(existsSync(css.path), css.path).toBe(true)
      const text = readFileSync(css.path, 'utf8')
      expect(text).toMatch(/font-display:\s*swap/)
      expect(text).not.toMatch(/https?:\/\//)
      const files = woff2Files(css.path)
      expect(files.length).toBeGreaterThan(0)
      for (const file of files) expect(existsSync(file), file).toBe(true)
    }
  })

  it(`covers ${GLYPHS} in the font files (T101)`, () => {
    const latin = new Set(woff2Files(cssFor(family, 'latin')!.path).flatMap((f) => [...woff2CodePoints(readFileSync(f))]))
    const ext = new Set(woff2Files(cssFor(family, 'latin-ext')!.path).flatMap((f) => [...woff2CodePoints(readFileSync(f))]))
    const missing = codes(GLYPHS).filter((c) => !latin.has(c) && !ext.has(c))
    expect(missing.map((c) => String.fromCodePoint(c))).toEqual([])
    const missingExt = codes(LATIN_EXT_ONLY).filter((c) => !ext.has(c))
    expect(missingExt.map((c) => String.fromCodePoint(c))).toEqual([])
  })
})

describe('no font request leaves the origin (T102)', () => {
  it('has no CDN in the stylesheets or the Nuxt config', () => {
    const config = readFileSync(join(root, 'nuxt.config.ts'), 'utf8')
    for (const text of [mainCss, themesCss]) expect(text).not.toMatch(/fonts\.(googleapis|gstatic)\.com|use\.typekit|cdn\./)
    expect(config).not.toMatch(/fonts\.(googleapis|gstatic)\.com/)
    expect(config).toMatch(/fonts:\s*false/)
  })

  it('imports no unused font package weights beyond the needed ones', () => {
    const spec = imports.filter((i) => !i.includes('nunito'))
    for (const entry of spec) expect(entry).toMatch(/\/(latin|latin-ext)-400\.css$/)
  })

  it('does not bundle the unused Mountains of Christmas font', () => {
    const pkg = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8'))
    expect(Object.keys(pkg.dependencies)).not.toContain('@fontsource/mountains-of-christmas')
  })
})

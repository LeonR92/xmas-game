import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { flattenKeys, missingKeys } from '../support/i18nKeys'

const load = (code: string) =>
  JSON.parse(readFileSync(new URL(`../../i18n/locales/${code}.json`, import.meta.url), 'utf8'))
const en = load('en')

describe('translation keys (T58)', () => {
  it.each(['de', 'hu'])('%s has every English key and no extra key', (code) => {
    const other = load(code)
    expect(missingKeys(en, other)).toEqual([])
    expect(missingKeys(other, en)).toEqual([])
  })

  it('has no empty string', () => {
    for (const code of ['de', 'en', 'hu']) {
      const messages = load(code)
      const empty = flattenKeys(messages).filter((key) => {
        const value = key.split('.').reduce((node: any, part) => node[part], messages)
        return String(value).trim() === ''
      })
      expect(empty, code).toEqual([])
    }
  })

  it('control: a missing key is reported', () => {
    const broken = JSON.parse(JSON.stringify(en))
    delete broken.start.title
    expect(missingKeys(en, broken)).toContain('start.title')
  })

  it('keeps song data out of the language files (titles stay in English, R19)', () => {
    expect(JSON.stringify(en)).not.toMatch(/Another One Bites/)
  })
})

function vueFiles(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name)
    return statSync(path).isDirectory() ? vueFiles(path) : path.endsWith('.vue') ? [path] : []
  })
}

describe('component hygiene', () => {
  const root = new URL('../../app/', import.meta.url).pathname
  const files = [...vueFiles(join(root, 'components')), ...vueFiles(join(root, 'pages')), join(root, 'app.vue')]

  it('has components to check', () => {
    expect(files.length).toBeGreaterThan(5)
  })

  it('has no hard-coded UI text in templates (D11, R19)', () => {
    const offenders: string[] = []
    for (const file of files) {
      const source = readFileSync(file, 'utf8')
      const template = /<template>([\s\S]*)<\/template>/.exec(source)?.[1] ?? ''
      const withoutMustache = template.replace(/\{\{[\s\S]*?\}\}/g, '')
      for (const match of withoutMustache.matchAll(/>([^<>]*[A-Za-z]{3,}[^<>]*)</g)) {
        if (match[1]!.trim()) offenders.push(`${file.replace(root, '')}: ${match[1]!.trim()}`)
      }
    }
    expect(offenders).toEqual([])
  })

  it('uses token classes only, no raw colors (D15)', () => {
    const offenders: string[] = []
    const palette = /\b(?:bg|text|border|ring|fill|stroke|from|to|via|outline|shadow|divide|decoration)-(?:red|green|blue|yellow|orange|pink|purple|gray|grey|slate|zinc|neutral|stone|amber|lime|emerald|teal|cyan|sky|indigo|violet|fuchsia|rose|black|white)(?:-\d{2,3})?\b/
    for (const file of [...files, ...vueFiles(join(root, '..', 'app'))]) {
      const source = readFileSync(file, 'utf8')
      const style = source.replace(/<style[\s\S]*?<\/style>/g, '')
      if (/#[0-9a-fA-F]{3,8}\b(?![0-9a-zA-Z_-])/.test(style.replace(/&#\d+;/g, '').replace(/href="#[^"]*"/g, '').replace(/url\(#[^)]*\)/g, ''))) {
        offenders.push(`${file.replace(root, '')}: hex color`)
      }
      if (/\b(?:rgb|rgba|hsl|oklch)\(/.test(source)) offenders.push(`${file.replace(root, '')}: color function`)
      if (palette.test(source)) offenders.push(`${file.replace(root, '')}: palette class`)
    }
    expect([...new Set(offenders)]).toEqual([])
  })
})

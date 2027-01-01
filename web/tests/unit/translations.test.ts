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

const REQUIRED_RULES_KEYS = [
  'button', 'title', 'description', 'close',
  'goal.title', 'goal.text',
  'roles.title', 'roles.guesser', 'roles.dj',
  'scoring.title', 'scoring.intro', 'scoring.both', 'scoring.one', 'scoring.none', 'scoring.christmas', 'scoring.giveUp',
  'gift.title', 'gift.intro',
  'win.title', 'win.text',
]
const lookup = (messages: any, path: string) => path.split('.').reduce((node: any, part) => node?.[part], messages)

describe('rules dialog texts (T95, A4)', () => {
  it.each(['de', 'en', 'hu'])('%s has every rules key with text', (code) => {
    const messages = load(code)
    const missing = REQUIRED_RULES_KEYS.filter((key) => typeof lookup(messages.rules, key) !== 'string' || !lookup(messages.rules, key).trim())
    expect(missing).toEqual([])
  })

  it('has no extra rules key that the dialog does not use', () => {
    expect(flattenKeys(en.rules).sort()).toEqual([...REQUIRED_RULES_KEYS].sort())
  })

  it.each(['de', 'hu'])('%s rules texts are translated, not copies of the English text', (code) => {
    const messages = load(code)
    const copies = REQUIRED_RULES_KEYS.filter((key) => lookup(messages.rules, key) === lookup(en.rules, key))
    expect(copies).toEqual([])
  })

  it('uses the same placeholders in every language', () => {
    const params = (text: string) => [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort().join(',')
    for (const code of ['de', 'hu']) {
      const messages = load(code)
      for (const key of REQUIRED_RULES_KEYS) {
        expect(params(lookup(messages.rules, key)), `${code} rules.${key}`).toBe(params(lookup(en.rules, key)))
      }
    }
  })
})

describe('gift card texts (T90, A3)', () => {
  it.each(['de', 'en', 'hu'])('%s has exactly the three cards, each a title and one short sentence', (code) => {
    const cards = load(code).gift.cards
    expect(Object.keys(cards).sort()).toEqual(['double_dip', 'encore', 'sleigh_boost'])
    for (const [name, card] of Object.entries<{ title: string; description: string }>(cards)) {
      expect(card.title.trim(), `${code} ${name} title`).not.toBe('')
      expect(card.description.trim().length, `${code} ${name} description`).toBeGreaterThan(10)
      expect(card.description, `${code} ${name}`).not.toMatch(/[.!?]\s+\S/)
      expect(card.description.length, `${code} ${name} is short`).toBeLessThan(90)
    }
  })

  it.each(['de', 'en', 'hu'])('%s names the three results and has no old judge text', (code) => {
    const messages = load(code)
    expect(Object.keys(messages.judge).sort()).toEqual(['both', 'none', 'one'])
    expect(Object.keys(messages.reveal.results).sort()).toEqual(['both', 'gave_up', 'none', 'one'])
    expect(Object.keys(messages.categories).sort()).toEqual(['christmas_bonus', 'gift_box', 'song', 'start', 'tree'])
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

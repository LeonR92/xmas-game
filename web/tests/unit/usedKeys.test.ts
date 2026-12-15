import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

const root = new URL('../../app/', import.meta.url).pathname
const en = JSON.parse(readFileSync(new URL('../../i18n/locales/en.json', import.meta.url), 'utf8'))

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name)
    if (statSync(path).isDirectory()) return files(path)
    return /\.(vue|ts)$/.test(path) ? [path] : []
  })
}

const lookup = (path: string) => path.split('.').reduce<any>((node, part) => node?.[part], en)

describe('translation keys used in the code', () => {
  const found: Array<{ file: string; key: string; dynamic: boolean }> = []
  for (const file of files(root)) {
    const source = readFileSync(file, 'utf8')
    for (const m of source.matchAll(/(?<![\w.])\$?(?:i18n\.)?\bt\(\s*(['"`])([\w.${}()?:' -]+?)\1/g)) {
      const key = m[2]!
      found.push({ file: file.replace(root, ''), key, dynamic: key.includes('${') })
    }
  }

  it('finds the keys', () => {
    expect(found.length).toBeGreaterThan(40)
  })

  it('every static key exists in en.json', () => {
    const missing = found.filter((f) => !f.dynamic && typeof lookup(f.key) !== 'string')
    expect(missing.map((f) => `${f.file}: ${f.key}`)).toEqual([])
  })

  it('every dynamic key has an existing group in en.json', () => {
    const missing = found.filter((f) => f.dynamic && typeof lookup(f.key.split('${')[0]!.replace(/\.$/, '')) !== 'object')
    expect(missing.map((f) => `${f.file}: ${f.key}`)).toEqual([])
  })
})

import { spawnSync } from 'node:child_process'
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

const web = new URL('../../', import.meta.url).pathname
const repo = join(web, '..')
const config = readFileSync(join(web, 'nuxt.config.ts'), 'utf8')
const pkg = JSON.parse(readFileSync(join(web, 'package.json'), 'utf8'))

describe('the web app is a static single-page app (T106, A5)', () => {
  it('turns server rendering off', () => {
    expect(config).toMatch(/^\s*ssr:\s*false,/m)
  })

  it('builds with nuxt generate', () => {
    expect(pkg.scripts.build).toBe('nuxt generate')
    expect(pkg.scripts['test:e2e']).toMatch(/^nuxt generate/)
    expect(Object.values(pkg.scripts as Record<string, string>).filter((s) => /nuxt build\b/.test(s))).toEqual([])
  })

  it('has no server folder and no server routes', () => {
    expect(existsSync(join(web, 'server'))).toBe(false)
    expect(existsSync(join(web, 'app/server'))).toBe(false)
    expect(config).not.toMatch(/serverHandlers|nitro:\s*\{[^}]*handlers/)
  })

  it('serves a static client page for every route', () => {
    // `nuxt generate` writes 200.html for a single-page app. The e2e server relies on it.
    const output = join(web, '.output/public')
    if (!existsSync(output)) return
    expect(existsSync(join(output, '200.html'))).toBe(true)
  })
})

describe('the example environment files (T103, A5)', () => {
  const read = (path: string) => readFileSync(join(repo, path), 'utf8')
  const SECRET_LOOKING = /(AIza[0-9A-Za-z_-]{20,}|sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,})/

  function variables(text: string) {
    return text
      .split('\n')
      .map((line, index, lines) => ({ line, previous: lines[index - 1] ?? '' }))
      .filter(({ line }) => /^[A-Z][A-Z0-9_]*=/.test(line))
      .map(({ line, previous }) => ({ name: line.split('=')[0]!, value: line.slice(line.indexOf('=') + 1), previous }))
  }

  it('web/.env.example lists every runtimeConfig value with a comment', () => {
    expect(existsSync(join(repo, 'web/.env.example'))).toBe(true)
    const text = read('web/.env.example')
    const listed = variables(text)
    const keys = [...(/public:\s*\{([\s\S]*?)\n\s*\},/.exec(config)?.[1] ?? '').matchAll(/^\s*(\w+):/gm)].map((m) => m[1]!)
    expect(keys.length).toBeGreaterThan(0)
    const expected = keys.map((key) => `NUXT_PUBLIC_${key.replace(/([A-Z])/g, '_$1').toUpperCase()}`)
    expect(listed.map((v) => v.name).sort()).toEqual(expected.sort())
    for (const variable of listed) expect(variable.previous.startsWith('#'), `${variable.name} has a comment`).toBe(true)
    expect(text).not.toMatch(SECRET_LOOKING)
  })

  it('the other two examples exist and hold no secret', () => {
    for (const path of ['backend/.env.example', 'pipeline/.env.example']) {
      expect(existsSync(join(repo, path)), path).toBe(true)
      expect(read(path)).not.toMatch(SECRET_LOOKING)
    }
  })
})

describe('git ignores .env files and keeps the examples (T104, A5)', () => {
  const ignored = (path: string) => spawnSync('git', ['check-ignore', '-q', path], { cwd: repo }).status === 0

  it.each(['.env', '.env.local', 'backend/.env', 'backend/.env.local', 'pipeline/.env', 'web/.env', 'web/.env.local', 'deploy/.env.production'])(
    'ignores %s',
    (path) => {
      expect(ignored(path)).toBe(true)
    },
  )

  it.each(['.env.example', 'backend/.env.example', 'pipeline/.env.example', 'web/.env.example'])('does not ignore %s', (path) => {
    expect(ignored(path)).toBe(false)
  })

  it('control: an ordinary file is not ignored', () => {
    expect(ignored('backend/app/main.py')).toBe(false)
  })
})

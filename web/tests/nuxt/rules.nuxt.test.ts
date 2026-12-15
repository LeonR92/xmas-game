import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { afterEach, describe, expect, it } from 'vitest'
import { byId, mountApp, openGame, settle } from '../support/harness'
import { clip, lobbyState } from '../support/states'
import { useLanguage } from '~/composables/useLanguage'
import { RULES } from '~/utils/rules'

const load = (code: string) =>
  JSON.parse(readFileSync(resolve(process.cwd(), `i18n/locales/${code}.json`), 'utf8'))
const LOCALES = { de: load('de'), en: load('en'), hu: load('hu') }

const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')
const dialogText = () => dialog()?.textContent ?? ''

async function openRules(wrapper: { find: (s: string) => any }) {
  await byId(wrapper, 'rules-button').trigger('click')
  await settle()
  return dialog()
}

const original = structuredClone(RULES)
afterEach(() => {
  Object.assign(RULES.scoring, original.scoring)
  RULES.christmasExtra = original.christmasExtra
  RULES.sleighBoost = original.sleighBoost
  RULES.treeSquare = original.treeSquare
})

describe('the Rules button is in the header of every page (T91, G17)', () => {
  it.each([
    ['home', async () => mountApp('/')],
    ['lobby', async () => (await openGame(lobbyState(1))).wrapper],
    ['game', async () => (await openGame(clip('guesser'))).wrapper],
    ['review', async () => mountApp('/review')],
  ])('on the %s page, next to the settings button', async (_name, mount) => {
    const wrapper = await mount()
    const rules = byId(wrapper, 'rules-button')
    const settings = byId(wrapper, 'settings-button')
    expect(rules.exists()).toBe(true)
    expect(rules.element.parentElement).toBe(settings.element.parentElement)
    expect(rules.attributes('aria-label')).toBe(LOCALES.en.rules.button)
    expect(rules.html()).toMatch(/book-open/)
    expect(rules.attributes('aria-haspopup')).toBe('dialog')
  })
})

describe('the dialog explains the game in the right order (T93)', () => {
  it.each(['de', 'en', 'hu'] as const)('shows all sections in %s in order', async (code) => {
    localStorage.setItem('xmas-lang', code)
    const wrapper = await mountApp('/')
    const modal = await openRules(wrapper)
    expect(modal).not.toBeNull()
    const messages = LOCALES[code].rules
    const sections = ['goal', 'roles', 'scoring', 'gift', 'win']
    const nodes = sections.map((id) => modal!.querySelector<HTMLElement>(`[data-testid="rules-${id}"]`))
    expect(nodes.every(Boolean)).toBe(true)
    // DOM order is the reading order
    const positions = nodes.map((node) => Array.from(modal!.querySelectorAll('[data-testid^="rules-"]')).indexOf(node!))
    expect(positions).toEqual([...positions].sort((a, b) => a - b))
    sections.forEach((id, index) => {
      expect(nodes[index]!.querySelector('h3')?.textContent?.trim()).toBe(messages[id].title)
    })
    expect(modal!.querySelector('[data-slot="title"]')?.textContent?.trim()).toBe(messages.title)
    expect(dialogText()).toContain(messages.close)
  })

  it('lists the scoring as a list with the numbers 3, 2 and 1 and the Christmas extra', async () => {
    const wrapper = await mountApp('/')
    const modal = await openRules(wrapper)
    const items = Array.from(modal!.querySelectorAll('[data-testid="rules-scoring"] li')).map((li) => li.textContent ?? '')
    expect(items).toHaveLength(4)
    expect(items[0]).toContain('3')
    expect(items[1]).toContain('2')
    expect(items[2]).toContain('1')
    expect(items[3]).toContain('1')
  })

  it('describes the three gift cards', async () => {
    const wrapper = await mountApp('/')
    const modal = await openRules(wrapper)
    const gift = modal!.querySelector('[data-testid="rules-gift"]')!.textContent ?? ''
    for (const card of ['sleigh_boost', 'double_dip', 'encore']) {
      expect(gift).toContain(LOCALES.en.gift.cards[card].title)
    }
  })

  it('follows a language change at once (G12)', async () => {
    const wrapper = await mountApp('/')
    await openRules(wrapper)
    expect(dialogText()).toContain(LOCALES.en.rules.goal.title)
    useLanguage().set('hu')
    await settle()
    expect(dialogText()).toContain(LOCALES.hu.rules.goal.title)
    expect(dialogText()).not.toContain(LOCALES.en.rules.goal.title)
  })
})

describe('the numbers come from one constant (T94, A4)', () => {
  it('shows changed numbers', async () => {
    RULES.scoring.both = 7
    RULES.scoring.one = 5
    RULES.scoring.none = 4
    RULES.christmasExtra = 9
    RULES.sleighBoost = 6
    RULES.treeSquare = 44
    const wrapper = await mountApp('/')
    await openRules(wrapper)
    const items = Array.from(dialog()!.querySelectorAll('[data-testid="rules-scoring"] li')).map((li) => li.textContent ?? '')
    expect(items[0]).toContain('7')
    expect(items[1]).toContain('5')
    expect(items[2]).toContain('4')
    expect(items[3]).toContain('9')
    expect(dialog()!.querySelector('[data-testid="rules-goal"]')!.textContent).toContain('44')
    expect(dialog()!.querySelector('[data-testid="rules-gift"]')!.textContent).toContain('6')
  })

  it.each(['de', 'en', 'hu'] as const)('has no digit in the %s rules, card and help texts', (code) => {
    const strings: string[] = []
    const collect = (node: unknown) => {
      if (typeof node === 'string') strings.push(node)
      else if (node && typeof node === 'object') Object.values(node).forEach(collect)
    }
    collect(LOCALES[code].rules)
    collect(LOCALES[code].gift.cards)
    collect(LOCALES[code].categoryHelp)
    expect(strings.filter((text) => /\d/.test(text))).toEqual([])
  })
})

describe('closing the dialog (T96, T99)', () => {
  it('closes with the Close button', async () => {
    const wrapper = await mountApp('/')
    await openRules(wrapper)
    expect(dialog()).not.toBeNull()
    document.querySelector<HTMLElement>('[data-testid="rules-close"]')!.click()
    await settle()
    expect(dialog()).toBeNull()
  })

  it('closes with Escape', async () => {
    const wrapper = await mountApp('/')
    await openRules(wrapper)
    dialog()!.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    await settle()
    expect(dialog()).toBeNull()
  })

  it('has a title and a description for screen readers', async () => {
    const wrapper = await mountApp('/')
    const modal = await openRules(wrapper)
    const labelled = modal!.getAttribute('aria-labelledby')
    expect(labelled).toBeTruthy()
    expect(document.getElementById(labelled!)?.textContent?.trim()).toBe(LOCALES.en.rules.title)
    expect(modal!.getAttribute('aria-describedby')).toBeTruthy()
  })

  it('opening and closing the rules sends nothing and changes nothing in the game', async () => {
    const { wrapper, socket } = await openGame(clip('dj', { turn: 3 }))
    const before = socket.sent.length
    await openRules(wrapper)
    document.querySelector<HTMLElement>('[data-testid="rules-close"]')!.click()
    await settle()
    expect(socket.sent.length).toBe(before)
    expect(byId(wrapper, 'dj-panel').exists()).toBe(true)
    expect(byId(wrapper, 'turn-banner').text()).toContain('Anna')
  })
})

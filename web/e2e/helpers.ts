import AxeBuilder from '@axe-core/playwright'
import { expect, type Browser, type BrowserContext, type Page } from '@playwright/test'
import { stubYouTube } from './fakeYouTube'

export const THEMES = ['bordeaux', 'pine', 'candy', 'neon'] as const
export const tid = (page: Page, id: string) => page.getByTestId(id)

export interface Player {
  context: BrowserContext
  page: Page
  client: string
}

export async function newPlayer(
  browser: Browser,
  client: string,
  options: { width?: number; height?: number; locale?: string } = {},
): Promise<Player> {
  const context = await browser.newContext({
    viewport: { width: options.width ?? 390, height: options.height ?? 780 },
    hasTouch: true,
    isMobile: true,
    locale: options.locale ?? 'en-GB',
    extraHTTPHeaders: { 'x-e2e-client': client },
    baseURL: 'http://localhost:4173',
  })
  await stubYouTube(context)
  const page = await context.newPage()
  return { context, page, client }
}

export async function control(page: Page, path: string, body: unknown) {
  const response = await page.request.post(`/test/${path}`, { data: body })
  expect(response.ok(), `${path} failed`).toBe(true)
}

export async function startGame(a: Player, b: Player, options: { first?: 0 | 1; dice?: number[] } = {}) {
  await a.page.goto('/')
  await tid(a.page, 'name-input').fill('Anna')
  await tid(a.page, 'new-room-button').click()
  await expect(tid(a.page, 'room-code')).toBeVisible()
  const code = (await tid(a.page, 'room-code').innerText()).trim()
  expect(code).toMatch(/^[A-Z]{4}$/)
  await control(a.page, 'first', { seat: options.first ?? 0 })
  await control(a.page, 'dice', { values: options.dice ?? [] })
  await b.page.goto('/')
  await tid(b.page, 'name-input').fill('Ben')
  await tid(b.page, 'code-input').fill(code)
  await tid(b.page, 'join-button').click()
  await expect(tid(b.page, 'turn-banner')).toBeVisible()
  await expect(tid(a.page, 'turn-banner')).toBeVisible()
  return code
}

export async function setTheme(page: Page, theme: string) {
  const open = (await tid(page, 'settings-panel').count()) > 0
  if (!open) await tid(page, 'settings-button').click()
  await tid(page, `theme-option-${theme}`).check({ force: true })
  await expect(page.locator('html')).toHaveAttribute('data-theme', theme)
  await tid(page, 'settings-button').click()
  await expect(tid(page, 'settings-panel')).toHaveCount(0)
}

export async function setLanguage(page: Page, language: string) {
  const open = (await tid(page, 'settings-panel').count()) > 0
  if (!open) await tid(page, 'settings-button').click()
  await tid(page, `lang-option-${language}`).check({ force: true })
  await expect(page.locator('html')).toHaveAttribute('lang', language)
  await tid(page, 'settings-button').click()
  await expect(tid(page, 'settings-panel')).toHaveCount(0)
}

/** Colors fade when the theme changes. Measure contrast after the fade, not in the middle of it. */
export async function settleTransitions(page: Page) {
  await page.evaluate(() =>
    Promise.all(
      document
        .getAnimations()
        .filter((a) => a instanceof CSSTransition)
        .map((a) => a.finished.catch(() => undefined)),
    ),
  )
}

export async function axeScan(page: Page, label: string) {
  await settleTransitions(page)
  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
    .analyze()
  const bad = results.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical')
  expect(
    bad.map((v) => `${label}: ${v.id} (${v.impact}) ${v.nodes.map((n) => n.target.join(' ')).join(' | ')}`),
  ).toEqual([])
}

export async function waitState(page: Page, id: string) {
  await expect(tid(page, id)).toBeVisible()
}

/** Reads the facts of a screen that must survive a reload. */
export async function snapshot(page: Page) {
  const text = async (id: string) => ((await tid(page, id).count()) ? (await tid(page, id).innerText()).trim() : null)
  return {
    role: await text('role-badge'),
    turn: await text('turn-banner'),
    category: await text('category-badge'),
    board: await tid(page, 'board-players').innerText(),
    cassettes: [await text('cassette-count-0'), await text('cassette-count-1')],
    bet: (await tid(page, 'bet-placed').count()) > 0,
    stage: await text('stage-label'),
  }
}

/**
 * Plays a scripted game and calls `at` at every screen the accessibility, touch and zoom tests check.
 * Anna (seat 0) guesses first. The die is scripted so the walk is the same every time.
 */
export async function walkThrough(
  browser: Browser,
  at: (name: string, pages: Page[]) => Promise<void>,
  viewport: { width: number; height: number } = { width: 390, height: 780 },
) {
  const a = await newPlayer(browser, 'A', viewport)
  const b = await newPlayer(browser, 'B', viewport)
  try {
    await a.page.goto('/')
    await expect(tid(a.page, 'new-room-button')).toBeVisible()
    await at('start', [a.page])
    await tid(a.page, 'name-input').fill('Anna')
    await tid(a.page, 'new-room-button').click()
    await expect(tid(a.page, 'room-code')).toBeVisible()
    const code = (await tid(a.page, 'room-code').innerText()).trim()
    await at('lobby', [a.page])

    await control(a.page, 'first', { seat: 0 })
    await control(a.page, 'dice', { values: [1, 4, 2] })
    await b.page.goto('/')
    await tid(b.page, 'name-input').fill('Ben')
    await tid(b.page, 'code-input').fill(code)
    await tid(b.page, 'join-button').click()

    // turn 1: Anna guesses, square 1 is Artist
    await expect(tid(a.page, 'roll-button')).toBeVisible()
    await expect(tid(b.page, 'turn-banner')).toBeVisible()
    await at('roll', [a.page, b.page])
    await tid(a.page, 'roll-button').click()
    await expect(tid(a.page, 'bet-button')).toBeVisible()
    await expect(tid(b.page, 'play-button')).toBeVisible()
    await at('betting', [a.page, b.page])
    await tid(a.page, 'bet-button').click()
    await expect(tid(b.page, 'bet-placed')).toBeVisible()
    await tid(b.page, 'play-button').click()
    await expect(tid(a.page, 'listening')).toBeVisible()
    await expect(tid(b.page, 'judge-correct')).toBeVisible()
    await at('clip', [a.page, b.page])
    await tid(b.page, 'judge-correct').click()
    await expect(tid(a.page, 'reveal-card')).toBeVisible()
    await expect(tid(b.page, 'reveal-card')).toBeVisible()
    await at('reveal', [a.page, b.page])
    await tid(a.page, 'continue-button').click()

    // turn 2: Ben guesses, square 4 is a Gift box
    await expect(tid(b.page, 'roll-button')).toBeVisible()
    await control(a.page, 'card', { code, card: 'sleigh_boost' })
    await tid(b.page, 'roll-button').click()
    await expect(tid(a.page, 'gift-card')).toBeVisible()
    await expect(tid(b.page, 'gift-card')).toBeVisible()
    await at('gift', [a.page, b.page])
    await tid(b.page, 'continue-button').click()

    // turn 3: Anna guesses and reaches the tree
    await expect(tid(a.page, 'roll-button')).toBeVisible()
    await control(a.page, 'position', { code, seat: 0, position: 28 })
    await tid(a.page, 'roll-button').click()
    await expect(tid(a.page, 'winner')).toBeVisible()
    await expect(tid(b.page, 'winner')).toBeVisible()
    await at('game-over', [a.page, b.page])
  } finally {
    await a.context.close()
    await b.context.close()
  }
}

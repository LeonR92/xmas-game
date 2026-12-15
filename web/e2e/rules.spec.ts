import { readFileSync } from 'node:fs'
import { expect, test, type Page } from '@playwright/test'
import { THEMES, axeScan, newPlayer, setTheme, snapshot, startGame, tid } from './helpers'

const load = (code: string) => JSON.parse(readFileSync(new URL(`../i18n/locales/${code}.json`, import.meta.url), 'utf8'))
const LOCALES: Record<string, any> = { de: load('de'), en: load('en'), hu: load('hu') }
const LOCALE_TAGS: Record<string, string> = { de: 'de-DE', en: 'en-GB', hu: 'hu-HU' }

const FONTS: Record<(typeof THEMES)[number], string> = {
  bordeaux: 'Berkshire Swash',
  pine: 'Playfair Display',
  candy: 'Baloo 2',
  neon: 'Righteous',
}

const dialog = (page: Page) => page.getByRole('dialog')
const focusedTestId = (page: Page) => page.evaluate(() => document.activeElement?.getAttribute('data-testid') ?? null)

test('T91: the Rules button is next to the settings button on home, lobby, game and review', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  const b = await newPlayer(browser, 'B')
  try {
    const check = async (page: Page, where: string) => {
      const rules = tid(page, 'rules-button')
      await expect(rules, where).toBeVisible()
      await expect(rules, where).toHaveAttribute('aria-label', LOCALES.en.rules.button)
      const sameRow = await page.evaluate(() => {
        const r = document.querySelector('[data-testid="rules-button"]')!.getBoundingClientRect()
        const s = document.querySelector('[data-testid="settings-button"]')!.getBoundingClientRect()
        return Math.abs(r.top - s.top) < 4 && r.right <= s.left + 1
      })
      expect(sameRow, `${where}: Rules is left of settings on one row`).toBe(true)
      expect(await rules.locator('[class*="book-open"]').count(), `${where}: book-open icon`).toBeGreaterThan(0)
    }
    await a.page.goto('/')
    await check(a.page, 'home')
    await tid(a.page, 'name-input').fill('Anna')
    await tid(a.page, 'new-room-button').click()
    await expect(tid(a.page, 'room-code')).toBeVisible()
    await check(a.page, 'lobby')
    const code = (await tid(a.page, 'room-code').innerText()).trim()
    await b.page.goto('/')
    await tid(b.page, 'name-input').fill('Ben')
    await tid(b.page, 'code-input').fill(code)
    await tid(b.page, 'join-button').click()
    await expect(tid(a.page, 'turn-banner')).toBeVisible()
    await check(a.page, 'game')
    await a.page.goto('/review')
    await check(a.page, 'review')
  } finally {
    await a.context.close()
    await b.context.close()
  }
})

for (const language of ['de', 'en', 'hu']) {
  test(`T92: the header fits on one line at 360 px in ${language}`, async ({ browser }) => {
    const player = await newPlayer(browser, 'A', { width: 360, height: 740, locale: LOCALE_TAGS[language] })
    try {
      await player.page.goto('/')
      await expect(tid(player.page, 'rules-button')).toBeVisible()
      const header = await player.page.evaluate(() => {
        const box = (id: string) => document.querySelector(`[data-testid="${id}"]`)!.getBoundingClientRect()
        const title = document.querySelector('[data-testid="app-title"]') as HTMLElement
        const root = document.documentElement
        return {
          title: box('app-title'),
          rules: box('rules-button'),
          settings: box('settings-button'),
          titleCut: title.scrollWidth > title.clientWidth + 1,
          lineHeight: Number.parseFloat(getComputedStyle(title).lineHeight) || title.getBoundingClientRect().height,
          overflow: root.scrollWidth > root.clientWidth + 1,
          text: title.textContent?.trim(),
        }
      })
      const centers = [header.title, header.rules, header.settings].map((r) => r.top + r.height / 2)
      expect(Math.max(...centers) - Math.min(...centers), 'one row').toBeLessThan(8)
      expect(header.title.height, 'the game name does not wrap').toBeLessThan(header.lineHeight * 1.5)
      expect(header.titleCut, 'the game name is not cut').toBe(false)
      expect(header.text).toBe(LOCALES[language].app.title)
      for (const button of [header.rules, header.settings]) {
        expect(button.width).toBeGreaterThanOrEqual(43.5)
        expect(button.height).toBeGreaterThanOrEqual(43.5)
      }
      expect(header.overflow, 'no horizontal scroll').toBe(false)
      await expect(tid(player.page, 'rules-button')).toHaveAttribute('aria-label', LOCALES[language].rules.button)
      await expect(tid(player.page, 'settings-button')).toHaveAttribute('aria-label', LOCALES[language].settings.button)
    } finally {
      await player.context.close()
    }
  })
}

test('T96: Escape, Close and a tap outside close the dialog and the focus returns to Rules', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  try {
    await a.page.goto('/')
    const open = async () => {
      await tid(a.page, 'rules-button').click()
      await expect(dialog(a.page)).toBeVisible()
    }
    await open()
    await a.page.keyboard.press('Escape')
    await expect(dialog(a.page)).toHaveCount(0)
    expect(await focusedTestId(a.page)).toBe('rules-button')

    await open()
    await tid(a.page, 'rules-close').click()
    await expect(dialog(a.page)).toHaveCount(0)
    expect(await focusedTestId(a.page)).toBe('rules-button')

    await open()
    await a.page.locator('[data-slot="overlay"]').click({ position: { x: 2, y: 2 } })
    await expect(dialog(a.page)).toHaveCount(0)
    expect(await focusedTestId(a.page)).toBe('rules-button')

    // opened and closed by the keyboard only
    await tid(a.page, 'rules-button').focus()
    await a.page.keyboard.press('Enter')
    await expect(dialog(a.page)).toBeVisible()
    await a.page.keyboard.press('Escape')
    await expect(dialog(a.page)).toHaveCount(0)
    expect(await focusedTestId(a.page)).toBe('rules-button')
  } finally {
    await a.context.close()
  }
})

test('T97: the focus stays inside the open dialog, the dialog has a title, axe is clean in every theme', async ({ browser }) => {
  test.setTimeout(120_000)
  const a = await newPlayer(browser, 'A')
  try {
    await a.page.goto('/')
    await tid(a.page, 'rules-button').click()
    await expect(dialog(a.page)).toBeVisible()
    for (let i = 0; i < 14; i++) {
      await a.page.keyboard.press('Tab')
      const inside = await a.page.evaluate(() => !!document.activeElement?.closest('[role="dialog"]'))
      expect(inside, `Tab ${i + 1} stays in the dialog`).toBe(true)
    }
    for (let i = 0; i < 6; i++) {
      await a.page.keyboard.press('Shift+Tab')
      expect(await a.page.evaluate(() => !!document.activeElement?.closest('[role="dialog"]'))).toBe(true)
    }
    const name = await dialog(a.page).getAttribute('aria-labelledby')
    expect(name).toBeTruthy()
    await expect(a.page.locator(`[id="${name}"]`)).toHaveText(LOCALES.en.rules.title)
    await a.page.keyboard.press('Escape')
    for (const theme of THEMES) {
      await setTheme(a.page, theme)
      await tid(a.page, 'rules-button').click()
      await expect(dialog(a.page)).toBeVisible()
      await axeScan(a.page, `rules dialog ${theme}`)
      await a.page.keyboard.press('Escape')
      await expect(dialog(a.page)).toHaveCount(0)
    }
  } finally {
    await a.context.close()
  }
})

test('T98: at 360 x 740 and 200% text the dialog scrolls inside itself and nothing scrolls sideways', async ({ browser }) => {
  for (const language of ['de', 'hu']) {
    const a = await newPlayer(browser, 'A', { width: 360, height: 740, locale: LOCALE_TAGS[language] })
    try {
      await a.page.goto('/')
      await a.page.addStyleTag({ content: 'html { font-size: 200% !important; }' })
      await tid(a.page, 'rules-button').click()
      await expect(dialog(a.page)).toBeVisible()
      const fit = await a.page.evaluate(() => {
        const d = document.querySelector('[role="dialog"]') as HTMLElement
        const r = d.getBoundingClientRect()
        const body = [...d.querySelectorAll<HTMLElement>('*')].find((el) => el.scrollHeight > el.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(el).overflowY))
        const root = document.documentElement
        return {
          inside: r.left >= 0 && r.top >= 0 && r.right <= innerWidth + 0.5 && r.bottom <= innerHeight + 0.5,
          scrollsInside: !!body,
          pageScrollsSideways: root.scrollWidth > root.clientWidth + 1,
          dialogScrollsSideways: d.scrollWidth > d.clientWidth + 1,
        }
      })
      expect(fit, language).toEqual({ inside: true, scrollsInside: true, pageScrollsSideways: false, dialogScrollsSideways: false })
      // the last section can be reached by scrolling, and Close stays on screen
      await tid(a.page, 'rules-win').scrollIntoViewIfNeeded()
      await expect(tid(a.page, 'rules-win')).toBeInViewport()
      await expect(tid(a.page, 'rules-close')).toBeInViewport()
    } finally {
      await a.context.close()
    }
  }
})

test('T99: opening the rules on one device sends nothing and changes nothing on the other', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  const b = await newPlayer(browser, 'B')
  const sent: string[] = []
  b.page.on('websocket', (socket) =>
    socket.on('framesent', (frame) => {
      const text = String(frame.payload)
      if (!text.includes('"ping"')) sent.push(text)
    }),
  )
  try {
    await startGame(a, b, { first: 0 })
    await expect(tid(b.page, 'judge-both')).toBeVisible()
    const before = await snapshot(a.page)
    sent.length = 0
    await tid(b.page, 'rules-button').click()
    await expect(dialog(b.page)).toBeVisible()
    await b.page.waitForTimeout(400)
    expect(sent).toEqual([])
    expect(await snapshot(a.page)).toEqual(before)
    await expect(tid(a.page, 'listening')).toBeVisible()
    await tid(b.page, 'rules-close').click()
    expect(sent).toEqual([])
    // the turn can still finish
    await tid(b.page, 'judge-one').click()
    await expect(tid(a.page, 'reveal-card')).toBeVisible()
  } finally {
    await a.context.close()
    await b.context.close()
  }
})

test('T100, T101, T102: each theme has its display font, the body stays Nunito, no reload, same-origin WOFF2', async ({ browser }) => {
  test.setTimeout(120_000)
  const a = await newPlayer(browser, 'A')
  const fontRequests: Array<{ url: string; type: string }> = []
  a.page.on('request', (request) => {
    if (request.resourceType() === 'font') fontRequests.push({ url: request.url(), type: request.resourceType() })
  })
  try {
    await a.page.goto('/')
    await expect(tid(a.page, 'rules-button')).toBeVisible()
    await a.page.evaluate(() => ((window as unknown as { __marker: number }).__marker = 1))
    for (const theme of THEMES) {
      await setTheme(a.page, theme)
      const result = await a.page.evaluate(async (family) => {
        const first = (node: Element | null) => (node ? getComputedStyle(node).fontFamily.split(',')[0]!.replaceAll('"', '').trim() : null)
        const faces = await document.fonts.load(`400 24px "${family}"`, 'őűŐŰäöüßéáí')
        return {
          title: first(document.querySelector('[data-testid="app-title"]')),
          heading: first(document.querySelector('h1, h2')),
          body: first(document.body),
          button: first(document.querySelector('[data-testid="new-room-button"]')),
          loaded: faces.length > 0 && faces.every((face) => face.status === 'loaded'),
          marker: (window as unknown as { __marker?: number }).__marker,
        }
      }, FONTS[theme])
      expect(result.title, `${theme} game name`).toBe(FONTS[theme])
      expect(result.heading, `${theme} heading`).toBe(FONTS[theme])
      expect(result.body, `${theme} body`).toBe('Nunito Variable')
      expect(result.button, `${theme} button`).toBe('Nunito Variable')
      expect(result.loaded, `${theme} font files for the German and Hungarian letters`).toBe(true)
      expect(result.marker, `${theme}: the page did not reload`).toBe(1)
    }
    expect(fontRequests.length).toBeGreaterThan(0)
    for (const request of fontRequests) {
      expect(new URL(request.url).origin, request.url).toBe('http://localhost:4173')
      expect(new URL(request.url).pathname, request.url).toMatch(/\.woff2$/)
    }
  } finally {
    await a.context.close()
  }
})

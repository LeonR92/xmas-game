import { expect, test, type Page } from '@playwright/test'
import { THEMES, control, newPlayer, setTheme, settleTransitions, tid, type Player } from './helpers'

/** T67 (Amendment A1, A3): on a phone the main control of every action phase is on screen without scrolling. */
const VIEWPORTS = [
  { width: 360, height: 740 },
  { width: 375, height: 812 },
]

async function assertReachable(page: Page, id: string, label: string) {
  await expect(tid(page, id), `${label}: ${id} exists`).toBeVisible()
  await settleTransitions(page)
  await expect
    .poll(
      async () =>
        page.evaluate((testId) => {
          const el = document.querySelector(`[data-testid="${testId}"]`) as HTMLElement | null
          if (!el) return 'missing'
          const r = el.getBoundingClientRect()
          const inside = r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight
          const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)
          const reachable = !!hit && el.contains(hit)
          return [
            inside ? 'inside' : `outside ${Math.round(r.top)}..${Math.round(r.bottom)} of ${innerHeight}`,
            scrollY === 0 ? 'top' : `scrolled ${scrollY}`,
            reachable ? 'tappable' : 'covered',
          ].join(', ')
        }, id),
      { message: `${label}: ${id} fully inside the viewport, page not scrolled, not covered`, timeout: 4000 },
    )
    .toBe('inside, top, tappable')
}

async function assertStartLabel(page: Page, label: string) {
  const result = await page.evaluate(() => {
    const el = document.querySelector('[data-testid="start-label"]') as HTMLElement | null
    if (!el) return 'missing label'
    const r = el.getBoundingClientRect()
    if (r.width === 0) return 'label has no size'
    const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)
    if (!hit || !el.contains(hit)) return 'label center is covered'
    for (const piece of document.querySelectorAll('[data-testid^="piece-"]')) {
      const p = piece.getBoundingClientRect()
      const overlap = p.left < r.right && p.right > r.left && p.top < r.bottom && p.bottom > r.top
      if (overlap) return `piece ${piece.getAttribute('data-testid')} overlaps the label`
    }
    return 'readable'
  })
  expect(result, `${label}: Start label`).toBe('readable')
}

async function eachTheme(pages: Array<[Page, string]>, check: (page: Page, id: string) => Promise<void>) {
  for (const theme of THEMES) {
    for (const [page, id] of pages) {
      await setTheme(page, theme)
      await check(page, id)
    }
  }
  for (const [page] of pages) await setTheme(page, 'bordeaux')
}

for (const viewport of VIEWPORTS) {
  test(`T67: main controls are on screen at ${viewport.width}x${viewport.height}`, async ({ browser }) => {
    test.setTimeout(240_000)
    const a: Player = await newPlayer(browser, 'A', viewport)
    const b: Player = await newPlayer(browser, 'B', viewport)
    const size = `${viewport.width}x${viewport.height}`
    try {
      await a.page.goto('/')
      await expect(tid(a.page, 'new-room-button')).toBeVisible()
      await tid(a.page, 'name-input').fill('Anna')
      await tid(a.page, 'new-room-button').click()
      await expect(tid(a.page, 'room-code')).toBeVisible()
      const code = (await tid(a.page, 'room-code').innerText()).trim()
      await control(a.page, 'first', { seat: 0 })
      await b.page.goto('/')
      await tid(b.page, 'name-input').fill('Ben')
      await tid(b.page, 'code-input').fill(code)
      await tid(b.page, 'join-button').click()

      // turn 1: the clip is on at once, and the Start label with both pieces on square 0
      await expect(tid(a.page, 'listening')).toBeVisible()
      await expect(tid(b.page, 'judge-both')).toBeVisible()
      // The DJ dock is tall, so the DJ board folds into the summary (A2). The guesser board shows the Start label.
      await eachTheme([[a.page, 'start-label']], async (p) => assertStartLabel(p, `${size} start`))
      await eachTheme(
        [[a.page, 'listening'], [b.page, 'play-button'], [b.page, 'judge-both'], [b.page, 'judge-one'], [b.page, 'judge-none']],
        (p, id) => assertReachable(p, id, `${size} clip`),
      )
      await tid(b.page, 'play-button').click()
      await expect(tid(b.page, 'replay-button')).toBeVisible()
      await eachTheme([[b.page, 'replay-button']], (p, id) => assertReachable(p, id, `${size} clip after play`))
      await tid(b.page, 'judge-both').click()
      await expect(tid(a.page, 'continue-button')).toBeVisible()
      await eachTheme(
        [[a.page, 'continue-button'], [b.page, 'continue-button']],
        (p, id) => assertReachable(p, id, `${size} reveal`),
      )
      await tid(a.page, 'continue-button').click()

      // turn 2: Ben answers onto the Gift box (square 3 plus "None correct" is square 4)
      await expect(tid(b.page, 'listening')).toBeVisible()
      await control(a.page, 'position', { code, seat: 1, position: 3 })
      await control(a.page, 'card', { code, card: 'encore' })
      await tid(a.page, 'judge-none').click()
      await tid(a.page, 'continue-button').click()
      await expect(tid(a.page, 'gift-card')).toBeVisible()
      await eachTheme(
        [[a.page, 'continue-button'], [b.page, 'continue-button']],
        (p, id) => assertReachable(p, id, `${size} gift`),
      )
      await tid(b.page, 'continue-button').click()

      // turn 3: Encore keeps Ben as the guesser. Anna judges and Ben reaches the tree.
      await expect(tid(b.page, 'listening')).toBeVisible()
      await control(a.page, 'position', { code, seat: 1, position: 28 })
      await tid(a.page, 'judge-both').click()
      await expect(tid(b.page, 'winner')).toBeVisible()
      await eachTheme(
        [[a.page, 'rematch-button'], [b.page, 'rematch-button']],
        (p, id) => assertReachable(p, id, `${size} game over`),
      )
    } finally {
      await a.context.close()
      await b.context.close()
    }
  })
}

import { expect, test, type Page } from '@playwright/test'
import { THEMES, control, newPlayer, setLanguage, setTheme, startGame, settleTransitions, tid, type Player } from './helpers'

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

/** R5: long names and the Double dip pill stay inside their cards, and nothing widens the page. */
async function overflowing(page: Page): Promise<string[]> {
  await settleTransitions(page)
  return page.evaluate(() => {
    const out: string[] = []
    const width = document.documentElement.clientWidth
    if (document.documentElement.scrollWidth > width) out.push(`page is ${document.documentElement.scrollWidth} wide on a ${width} screen`)
    for (const el of document.querySelectorAll<HTMLElement>('header *, #main *, [data-testid="action-dock"] *')) {
      if (!el.offsetParent || el.closest('.sr-only, svg, [data-testid="board-visual"]')) continue
      const r = el.getBoundingClientRect()
      const parent = el.parentElement!.getBoundingClientRect()
      if (r.width > 0 && (r.right > parent.right + 1 || r.left < parent.left - 1)) {
        out.push(`${el.dataset.testid ?? el.tagName} "${el.textContent?.trim().slice(0, 24)}" leaves its parent`)
      }
    }
    return out
  })
}

for (const language of ['de', 'en', 'hu']) {
  test(`R5: long names and Double dip fit on a 320 px phone (${language})`, async ({ browser }) => {
    const a = await newPlayer(browser, 'A', { width: 320, height: 568 })
    const b = await newPlayer(browser, 'B', { width: 320, height: 568 })
    try {
      const problems: string[] = []
      const check = async (page: Page, screen: string) => problems.push(...(await overflowing(page)).map((p) => `${screen}: ${p}`))
      await a.page.goto('/')
      await setLanguage(a.page, language)
      await check(a.page, 'start')
      await tid(a.page, 'name-input').fill('Maximiliana-Sophia')
      await tid(a.page, 'new-room-button').click()
      await expect(tid(a.page, 'room-code')).toBeVisible()
      await check(a.page, 'lobby')
      const code = (await tid(a.page, 'room-code').innerText()).trim()
      await control(a.page, 'first', { seat: 0 })
      await b.page.goto('/')
      await setLanguage(b.page, language)
      await tid(b.page, 'name-input').fill('Bartholomäus Kiss')
      await tid(b.page, 'code-input').fill(code)
      await tid(b.page, 'join-button').click()
      await expect(tid(b.page, 'judge-both')).toBeVisible()
      await check(a.page, 'listening')
      await check(b.page, 'dj')
      await control(a.page, 'position', { code, seat: 0, position: 3 })
      await control(a.page, 'card', { code, card: 'double_dip' })
      await tid(b.page, 'judge-none').click()
      await check(a.page, 'reveal')
      await tid(a.page, 'continue-button').click()
      await expect(tid(a.page, 'gift-card')).toBeVisible()
      await check(a.page, 'gift')
      const pill = await tid(a.page, 'double-dip-0').evaluate((el) => {
        const card = el.closest('li')!
        return { inside: el.getBoundingClientRect().right <= card.getBoundingClientRect().right, height: card.getBoundingClientRect().height }
      })
      expect(pill.inside).toBe(true)
      expect(pill.height, 'the name is not squeezed into a column of letters').toBeLessThan(150)
      await tid(a.page, 'continue-button').click()
      await expect(tid(b.page, 'listening')).toBeVisible()
      await check(a.page, 'dj with double dip')
      expect(problems).toEqual([])
    } finally {
      await a.context.close()
      await b.context.close()
    }
  })
}

for (const [first, second, boards] of [['Anna', 'Ben', 2], ['Maximiliana-Sophia', 'Bartholomäus Kiss', 1]] as const) {
  test(`R6: the board of ${first} and ${second} is not cut off by the dock`, async ({ browser }) => {
    const a = await newPlayer(browser, 'A', { width: 390, height: 844 })
    const b = await newPlayer(browser, 'B', { width: 390, height: 844 })
    try {
      await a.page.goto('/')
      await tid(a.page, 'name-input').fill(first)
      await tid(a.page, 'new-room-button').click()
      const code = (await tid(a.page, 'room-code').innerText()).trim()
      await control(a.page, 'first', { seat: 0 })
      await b.page.goto('/')
      await tid(b.page, 'name-input').fill(second)
      await tid(b.page, 'code-input').fill(code)
      await tid(b.page, 'join-button').click()
      await expect(tid(b.page, 'judge-both')).toBeVisible()
      for (const page of [a.page, b.page]) {
        // The board, or its summary when the names leave too little room for a readable board.
        await expect
          .poll(() =>
            page.evaluate(() => {
              const dock = document.querySelector('[data-testid="action-dock"]')!.getBoundingClientRect()
              const board = document.querySelector('[data-testid="board-visual"], [data-testid="board-summary"]')!
              return Math.round(board.getBoundingClientRect().bottom - dock.top)
            }),
          )
          .toBeLessThanOrEqual(0)
      }
      const shown = (await tid(a.page, 'board-visual').count()) + (await tid(b.page, 'board-visual').count())
      expect(shown).toBeGreaterThanOrEqual(boards)
    } finally {
      await a.context.close()
      await b.context.close()
    }
  })
}

test('R8: in landscape the DJ plays and judges without scrolling the dock', async ({ browser }) => {
  const a = await newPlayer(browser, 'A', { width: 844, height: 390 })
  const b = await newPlayer(browser, 'B', { width: 844, height: 390 })
  try {
    await a.page.goto('/')
    await tid(a.page, 'name-input').fill('Anna')
    await tid(a.page, 'new-room-button').click()
    const code = (await tid(a.page, 'room-code').innerText()).trim()
    await control(a.page, 'first', { seat: 0 })
    await b.page.goto('/')
    await tid(b.page, 'name-input').fill('Ben')
    await tid(b.page, 'code-input').fill(code)
    await tid(b.page, 'join-button').click()
    for (const id of ['play-button', 'judge-both', 'judge-one', 'judge-none']) await assertReachable(b.page, id, '844x390 clip')
  } finally {
    await a.context.close()
    await b.context.close()
  }
})

test('R9: with the trouble panel open only "Next song" is a filled button', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  const b = await newPlayer(browser, 'B')
  try {
    await startGame(a, b, { first: 0 })
    const filled = () =>
      b.page.evaluate(() =>
        [...document.querySelectorAll<HTMLElement>('[data-testid="dj-panel"] button')]
          .filter((el) => !/^(rgba\(0, 0, 0, 0\)|transparent)$/.test(getComputedStyle(el).backgroundColor))
          .map((el) => el.dataset.testid),
      )
    await tid(b.page, 'play-button').click()
    await expect(tid(b.page, 'replay-button')).toBeVisible()
    await b.page.mouse.move(0, 0)
    await expect.poll(filled).toEqual(['replay-button'])
    await tid(b.page, 'trouble-toggle').click()
    await expect(tid(b.page, 'trouble-panel')).toBeVisible()
    await b.page.mouse.move(0, 0)
    await expect.poll(filled).toEqual(['next-song-button'])
  } finally {
    await a.context.close()
    await b.context.close()
  }
})

test('R6: opening the legend does not make the board flicker', async ({ browser }) => {
  const a = await newPlayer(browser, 'A', { width: 360, height: 740 })
  const b = await newPlayer(browser, 'B', { width: 390, height: 844 })
  try {
    await startGame(a, b, { first: 0 })
    for (const { page } of [a, b]) {
      await tid(page, 'legend-toggle').click()
      await settleTransitions(page)
      const swaps = await page.evaluate(async () => {
        let count = 0
        const observer = new MutationObserver((records) => (count += records.length))
        observer.observe(document.getElementById('board-panel')!, { childList: true })
        await new Promise((resolve) => setTimeout(resolve, 1000))
        observer.disconnect()
        return count
      })
      expect(swaps).toBe(0)
      await expect(page.locator('#board-legend')).toBeVisible()
    }
  } finally {
    await a.context.close()
    await b.context.close()
  }
})

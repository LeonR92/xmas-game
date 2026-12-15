import { expect, test, type Page } from '@playwright/test'
import { control, newPlayer, settleTransitions, setTheme, tid, walkThrough } from './helpers'

/** T68 (Amendment A2): nothing is half under the dock, the Candy board is light, the board can be hidden. */
const VIEWPORTS = [
  { width: 360, height: 740 },
  { width: 375, height: 812 },
]

async function underDock(page: Page): Promise<string[]> {
  return page.evaluate(() => {
    const dock = document.querySelector('[data-testid="action-dock"]')
    if (!dock) return []
    const d = dock.getBoundingClientRect()
    const out: string[] = []
    const nodes = document.querySelectorAll<HTMLElement>('button, a[href], input, select, textarea, summary, [tabindex="0"]')
    for (const el of nodes) {
      if (dock.contains(el) || el.matches('a[href="#main"]')) continue
      const s = getComputedStyle(el)
      if (s.display === 'none' || s.visibility === 'hidden') continue
      const r = el.getBoundingClientRect()
      if (r.width < 2 || r.height < 2) continue
      const overlaps = r.left < d.right && r.right > d.left && r.top < d.bottom && r.bottom > d.top
      if (overlaps) out.push(`${el.getAttribute('data-testid') ?? el.textContent?.trim().slice(0, 20)} ${Math.round(r.top)}..${Math.round(r.bottom)} vs dock top ${Math.round(d.top)}`)
    }
    return out
  })
}

for (const viewport of VIEWPORTS) {
  test(`T68: no control is under the dock at ${viewport.width}x${viewport.height}`, async ({ browser }) => {
    test.setTimeout(240_000)
    const problems: string[] = []
    await walkThrough(
      browser,
      async (name, pages) => {
        for (const [i, page] of pages.entries()) {
          await settleTransitions(page)
          expect(await page.evaluate(() => scrollY)).toBe(0)
          for (const item of await underDock(page)) problems.push(`${name}#${i}: ${item}`)
        }
      },
      viewport,
    )
    expect(problems).toEqual([])
  })
}

test('T68: at 360x740 with the three judge buttons the summary or the board is above the dock', async ({ browser }) => {
  const a = await newPlayer(browser, 'A', { width: 360, height: 740 })
  const b = await newPlayer(browser, 'B', { width: 360, height: 740 })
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
    await expect(tid(b.page, 'judge-one')).toBeVisible()
    await settleTransitions(b.page)
    const where = await b.page.evaluate(() => {
      const dock = document.querySelector('[data-testid="action-dock"]')!.getBoundingClientRect()
      const el = (document.querySelector('[data-testid="board-summary"]') ?? document.querySelector('[data-testid="board-visual"]')) as HTMLElement | null
      if (!el) return 'neither summary nor board'
      const r = el.getBoundingClientRect()
      return r.top >= 0 && r.bottom <= dock.top + 1 ? 'in view' : `at ${Math.round(r.top)}..${Math.round(r.bottom)}, dock top ${Math.round(dock.top)}`
    })
    expect(where).toBe('in view')
    expect(await b.page.evaluate(() => scrollY)).toBe(0)
  } finally {
    await a.context.close()
    await b.context.close()
  }
})

test('T68: the Candy Cane board ground is light snow', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  const b = await newPlayer(browser, 'B')
  try {
    await a.page.goto('/')
    await tid(a.page, 'name-input').fill('Anna')
    await tid(a.page, 'new-room-button').click()
    const code = (await tid(a.page, 'room-code').innerText()).trim()
    await control(a.page, 'first', { seat: 0 }) // Anna guesses, so her dock is small and the board is shown
    await b.page.goto('/')
    await tid(b.page, 'name-input').fill('Ben')
    await tid(b.page, 'code-input').fill(code)
    await tid(b.page, 'join-button').click()
    await expect(tid(a.page, 'board-visual')).toBeVisible()
    await setTheme(a.page, 'candy')
    await settleTransitions(a.page)
    const luminance = await a.page.evaluate(() => {
      const c = getComputedStyle(document.querySelector('[data-testid="board-visual"]')!).backgroundColor
      const m = c.match(/[\d.]+/g)!.map(Number)
      const lin = (v: number) => ((v / 255) <= 0.04045 ? v / 255 / 12.92 : (((v / 255) + 0.055) / 1.055) ** 2.4)
      return 0.2126 * lin(m[0]!) + 0.7152 * lin(m[1]!) + 0.0722 * lin(m[2]!)
    })
    expect(luminance).toBeGreaterThan(0.8)
  } finally {
    await a.context.close()
    await b.context.close()
  }
})

test('T68: hide and show the board by keyboard, summary text, choice kept after reload', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  const b = await newPlayer(browser, 'B')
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
    await expect(tid(a.page, 'board-visual')).toBeVisible()
    const toggle = tid(a.page, 'board-toggle')
    await toggle.focus()
    await a.page.keyboard.press('Enter')
    await expect(tid(a.page, 'board-summary')).toHaveText('Anna Start · Ben Start')
    await expect(toggle).toHaveAttribute('aria-expanded', 'false')
    await expect(tid(a.page, 'board-visual')).toHaveCount(0)
    await a.page.reload()
    await expect(tid(a.page, 'board-summary')).toBeVisible()
    await tid(a.page, 'board-toggle').focus()
    await a.page.keyboard.press('Space')
    await expect(tid(a.page, 'board-visual')).toBeVisible()
    await a.page.reload()
    await expect(tid(a.page, 'board-visual')).toBeVisible()
  } finally {
    await a.context.close()
    await b.context.close()
  }
})

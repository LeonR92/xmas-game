import { expect, test } from '@playwright/test'
import { THEMES, axeScan, control, newPlayer, setTheme, startGame, tid, walkThrough } from './helpers'
import type { Page } from '@playwright/test'

test('T59: axe finds no serious or critical issue on any screen in any theme', async ({ browser }) => {
  test.setTimeout(240_000)
  await walkThrough(browser, async (name, pages) => {
    for (const [index, page] of pages.entries()) {
      for (const theme of THEMES) {
        await setTheme(page, theme)
        await axeScan(page, `${name}#${index} ${theme}`)
      }
      await setTheme(page, 'bordeaux')
    }
  })
})

test('T59: axe on the unknown-room error screen', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  await a.page.goto('/')
  await a.page.evaluate(() =>
    localStorage.setItem('xmas-seat-ZZZZ', JSON.stringify({ code: 'ZZZZ', seat: 0, name: 'Anna', token: 'nope' })),
  )
  await a.page.goto('/room/ZZZZ')
  await expect(tid(a.page, 'room-error')).toBeVisible()
  await axeScan(a.page, 'room-error')
  await a.context.close()
})

async function focusVisible(page: Page): Promise<string | true> {
  return page.evaluate(() => {
    const el = document.activeElement as HTMLElement | null
    if (!el || el === document.body) return 'focus is on the page body'
    const s = getComputedStyle(el)
    const outline = s.outlineStyle !== 'none' && Number.parseFloat(s.outlineWidth) >= 2
    return outline ? true : `no visible focus indicator on <${el.tagName.toLowerCase()} ${el.getAttribute('data-testid') ?? el.textContent?.trim().slice(0, 20)}>`
  })
}

/** Tabs until the element with this test id has focus. Fails if the focus indicator is not visible. */
async function keyTo(page: Page, id: string) {
  for (let i = 0; i < 60; i++) {
    await page.keyboard.press('Tab')
    expect(await focusVisible(page), `after Tab ${i + 1} towards ${id}`).toBe(true)
    const hit = await page.evaluate((target) => document.activeElement?.closest(`[data-testid="${target}"]`) !== null, id)
    if (hit) return
  }
  throw new Error(`Could not reach ${id} with the keyboard`)
}

async function keyPress(page: Page, id: string) {
  await keyTo(page, id)
  await page.keyboard.press('Enter')
}

test('T60: a full turn and a gift turn work with the keyboard only', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  const b = await newPlayer(browser, 'B')
  const code = await startGame(a, b, { first: 0 })
  await expect(tid(a.page, 'listening')).toBeVisible()
  await keyPress(b.page, 'play-button')
  await expect(tid(b.page, 'replay-button')).toBeVisible()
  await keyPress(b.page, 'judge-both')
  await expect(tid(a.page, 'reveal-card')).toBeVisible()
  await keyPress(a.page, 'continue-button')
  await expect(tid(b.page, 'listening')).toBeVisible()
  await expect(tid(a.page, 'judge-none')).toBeVisible()
  // gift turn: Ben is on square 3, "None correct" moves him onto the Gift box
  await control(a.page, 'position', { code, seat: 1, position: 3 })
  await control(a.page, 'card', { code, card: 'double_dip' })
  await keyPress(a.page, 'judge-none')
  await expect(tid(b.page, 'reveal-card')).toBeVisible()
  await keyPress(b.page, 'continue-button')
  await expect(tid(a.page, 'gift-card')).toBeVisible()
  await keyPress(a.page, 'continue-button')
  await expect(tid(a.page, 'listening')).toBeVisible()
  await a.context.close()
  await b.context.close()
})

test('T60: the settings menu works with the keyboard and Escape closes it', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  await a.page.goto('/')
  await expect(tid(a.page, 'new-room-button')).toBeVisible()
  await keyTo(a.page, 'settings-button')
  await a.page.keyboard.press('Enter')
  await expect(tid(a.page, 'settings-panel')).toBeVisible()
  await a.page.keyboard.press('Escape')
  await expect(tid(a.page, 'settings-panel')).toHaveCount(0)
  await a.context.close()
})

async function smallTargets(page: Page) {
  return page.evaluate(() => {
    const out: string[] = []
    const nodes = document.querySelectorAll<HTMLElement>('button, a[href], input, select, textarea, summary, [role="button"]')
    for (const el of nodes) {
      const style = getComputedStyle(el)
      if (style.visibility === 'hidden' || style.display === 'none') continue
      // The skip link is hidden until it gets focus. Then it is large.
      if (el.matches('a[href="#main"]')) continue
      let box = el.getBoundingClientRect()
      // A radio button is operated through its label, which is the touch target.
      if (el instanceof HTMLInputElement && (el.type === 'radio' || el.type === 'checkbox')) {
        const label = el.closest('label') ?? document.querySelector(`label[for="${el.id}"]`)
        if (label) box = label.getBoundingClientRect()
      }
      if (box.width === 0 && box.height === 0) continue
      if (box.width < 43.5 || box.height < 43.5) {
        out.push(`${el.tagName.toLowerCase()}[${el.getAttribute('data-testid') ?? el.textContent?.trim().slice(0, 20)}] ${Math.round(box.width)}x${Math.round(box.height)}`)
      }
    }
    return out
  })
}

test('T64: every control is at least 44 x 44 px on a phone', async ({ browser }) => {
  test.setTimeout(240_000)
  const small: string[] = []
  await walkThrough(
    browser,
    async (name, pages) => {
      for (const page of pages) {
        for (const item of await smallTargets(page)) small.push(`${name}: ${item}`)
        await page.getByTestId('settings-button').click()
        for (const item of await smallTargets(page)) small.push(`${name} settings: ${item}`)
        await page.getByTestId('settings-button').click()
      }
    },
    { width: 360, height: 740 },
  )
  expect([...new Set(small)]).toEqual([])
})

async function clipping(page: Page) {
  return page.evaluate(() => {
    const out: string[] = []
    const root = document.documentElement
    if (root.scrollWidth > root.clientWidth + 1) out.push(`horizontal scroll ${root.scrollWidth} > ${root.clientWidth}`)
    for (const el of document.querySelectorAll<HTMLElement>('body *')) {
      const s = getComputedStyle(el)
      if (s.display === 'none' || s.visibility === 'hidden') continue
      if (el.closest('[aria-hidden="true"]')) continue
      // Visually hidden text (screen reader only, skip link until focused) is not on screen.
      const box0 = el.getBoundingClientRect()
      if (box0.width <= 1 || box0.height <= 1 || s.clip !== 'auto' || el.closest('.sr-only')) continue
      const hasText = Array.from(el.childNodes).some((n) => n.nodeType === 3 && (n.textContent ?? '').trim())
      if (!hasText) continue
      const clipsX = s.overflowX === 'hidden' || s.overflowX === 'clip' || s.textOverflow === 'ellipsis'
      const clipsY = s.overflowY === 'hidden' || s.overflowY === 'clip'
      if (clipsX && el.scrollWidth > el.clientWidth + 1) out.push(`${el.tagName} clipped x: ${el.textContent?.trim().slice(0, 30)}`)
      if (clipsY && el.scrollHeight > el.clientHeight + 1) out.push(`${el.tagName} clipped y: ${el.textContent?.trim().slice(0, 30)}`)
      const box = el.getBoundingClientRect()
      if (box.right > root.clientWidth + 1 && box.width > 0) out.push(`${el.tagName} sticks out: ${el.textContent?.trim().slice(0, 30)}`)
    }
    return out
  })
}

test('T65: at 200% text size no text is cut off and nothing scrolls sideways', async ({ browser }) => {
  test.setTimeout(240_000)
  const problems: string[] = []
  await walkThrough(
    browser,
    async (name, pages) => {
      for (const page of pages) {
        await page.addStyleTag({ content: 'html { font-size: 200% !important; }' })
        await page.waitForTimeout(150)
        for (const item of await clipping(page)) problems.push(`${name}: ${item}`)
      }
    },
    { width: 360, height: 740 },
  )
  expect([...new Set(problems)]).toEqual([])
})

test('T19 in a real layout: the overlay covers every point of the player', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  const b = await newPlayer(browser, 'B')
  await startGame(a, b, { first: 0 })
  await expect(tid(b.page, 'play-button')).toBeVisible()
  const covered = await b.page.evaluate(() => {
    const frame = document.querySelector('[data-testid="player-host"] iframe') as HTMLElement
    const overlay = document.querySelector('[data-testid="deck-overlay"]') as HTMLElement
    frame.scrollIntoView({ block: 'center' })
    const r = frame.getBoundingClientRect()
    const pts = [
      [r.left + 16, r.top + 16], [r.right - 16, r.top + 16], [r.left + 16, r.bottom - 16],
      [r.right - 16, r.bottom - 16], [r.left + r.width / 2, r.top + r.height / 2],
    ]
    return pts.map(([x, y]) => overlay.contains(document.elementFromPoint(x!, y!)))
  })
  expect(covered).toEqual([true, true, true, true, true])
  await a.context.close()
  await b.context.close()
})

test('T63 in a real browser: reduced motion removes snow and stops the animations', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  await a.page.emulateMedia({ reducedMotion: 'reduce' })
  await a.page.goto('/')
  await expect(tid(a.page, 'snow')).toHaveCount(0)
  const animated = await a.page.evaluate(() =>
    Array.from(document.querySelectorAll<HTMLElement>('body *')).filter((el) => {
      const s = getComputedStyle(el)
      return s.animationName !== 'none' && Number.parseFloat(s.animationDuration) > 0.01
    }).length,
  )
  expect(animated).toBe(0)
  await a.context.close()
})

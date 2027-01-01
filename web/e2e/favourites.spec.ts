import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'
import { THEMES, axeScan, control, newPlayer, setTheme, settleTransitions, startGame, tid } from './helpers'

const en = JSON.parse(readFileSync(new URL('../i18n/locales/en.json', import.meta.url), 'utf8'))

test('R1, R3, R4: one game with a give-up and a like, on a 320 px phone', async ({ browser }) => {
  test.setTimeout(180_000)
  const a = await newPlayer(browser, 'A', { width: 320, height: 568 })
  const b = await newPlayer(browser, 'B', { width: 320, height: 568 })
  const fits = async (screen: string, ids: string[]) => {
    for (const id of ids) {
      const box = (await tid(a.page, id).boundingBox())!
      expect(box.width, `${screen}: ${id} width`).toBeGreaterThanOrEqual(43.5)
      expect(box.height, `${screen}: ${id} height`).toBeGreaterThanOrEqual(43.5)
    }
    expect(await a.page.evaluate(() => document.documentElement.scrollWidth - innerWidth), screen).toBeLessThanOrEqual(0)
    // The theme list needs more height than this phone has above the dock.
    for (const theme of THEMES) {
      await a.page.setViewportSize({ width: 320, height: 1000 })
      await setTheme(a.page, theme)
      await a.page.setViewportSize({ width: 320, height: 568 })
      await axeScan(a.page, `${screen} ${theme}`)
    }
  }
  try {
    const code = await startGame(a, b, { first: 0 })
    await expect(tid(b.page, 'give-up-button')).toHaveCount(0)
    await fits('clip', ['give-up-button', 'liked-button'])
    await tid(a.page, 'give-up-button').click()
    for (const page of [a.page, b.page]) await expect(tid(page, 'reveal-result')).toContainText(en.reveal.results.gave_up)

    const title = (await tid(a.page, 'reveal-title').innerText()).trim()
    await tid(a.page, 'like-button').click()
    await expect(tid(a.page, 'like-button')).toHaveAttribute('aria-pressed', 'true')
    await expect(tid(b.page, 'like-button')).toHaveAttribute('aria-pressed', 'false')
    await a.page.reload()
    await expect(tid(a.page, 'like-button')).toHaveAttribute('aria-pressed', 'true')
    await fits('reveal', ['like-button', 'continue-button'])
    await tid(a.page, 'continue-button').click()

    // The list is there while the next song plays.
    await expect(tid(b.page, 'listening')).toBeVisible()
    await tid(a.page, 'liked-button').click()
    const dialog = a.page.getByRole('dialog')
    await expect(dialog.getByTestId('liked-song')).toContainText(title)
    await axeScan(a.page, 'liked dialog')
    await a.page.keyboard.press('Escape')
    await expect(dialog).toHaveCount(0)
    await expect(tid(a.page, 'liked-button')).toBeFocused()
    await control(a.page, 'position', { code, seat: 1, position: 29 })
    await tid(a.page, 'judge-both').click()
    await expect(tid(a.page, 'liked-song')).toHaveCount(1)
    await expect(tid(a.page, 'liked-song')).toContainText(title)
    await expect(tid(a.page, 'liked-song').getByRole('link')).toHaveAttribute('target', '_blank')
    await expect(tid(b.page, 'liked-empty')).toHaveText(en.liked.empty)
    await fits('game over', ['like-button', 'rematch-button'])
  } finally {
    await a.context.close()
    await b.context.close()
  }
})

for (const [width, height, atLeast] of [[360, 740, 280], [390, 844, 350]] as const) {
  for (const locale of ['en-GB', 'de-DE', 'hu-HU']) {
    test(`A1.3: the guesser's board is big and readable at ${width}x${height} (${locale})`, async ({ browser }) => {
      const a = await newPlayer(browser, 'A', { width, height, locale })
      const b = await newPlayer(browser, 'B', { width, height, locale })
      try {
        await startGame(a, b, { first: 0 })
        await expect(tid(a.page, 'give-up-button')).toBeInViewport({ ratio: 1 })
        await settleTransitions(a.page)
        const board = (await tid(a.page, 'board-visual').boundingBox())!
        expect(board.width).toBeGreaterThanOrEqual(atLeast)
        expect(board.y + board.height).toBeLessThanOrEqual((await tid(a.page, 'action-dock').boundingBox())!.y)
        const size = await tid(a.page, 'square-10').locator('span').last().evaluate((el) => Number.parseFloat(getComputedStyle(el).fontSize))
        expect(size).toBeGreaterThanOrEqual(11.5)
      } finally {
        await a.context.close()
        await b.context.close()
      }
    })
  }
}

test('A1.3: "Show board" gives the DJ of a small phone the board at full width', async ({ browser }) => {
  const a = await newPlayer(browser, 'A', { width: 360, height: 640 })
  const b = await newPlayer(browser, 'B', { width: 360, height: 640 })
  try {
    await startGame(a, b, { first: 0 })
    await expect(tid(b.page, 'board-summary')).toBeVisible()
    await tid(b.page, 'board-toggle').click()
    expect((await tid(b.page, 'board-visual').boundingBox())!.width).toBeGreaterThanOrEqual(360 - 33)
  } finally {
    await a.context.close()
    await b.context.close()
  }
})

import { expect, test } from '@playwright/test'
import { THEMES, axeScan, newPlayer, setTheme, tid } from './helpers'

const PASS = 'e2e-review-passphrase'

test('review: wrong passphrase is refused, the right one opens the list, Good marks a song and moves focus', async ({ browser }) => {
  const p = await newPlayer(browser, 'R')
  try {
    await p.page.goto('/review')
    await tid(p.page, 'passphrase-input').fill('not-it')
    await tid(p.page, 'login-button').click()
    await expect(tid(p.page, 'login-error')).toHaveText(/wrong passphrase/i)
    expect(await tid(p.page, 'passphrase-input').inputValue()).toBe('not-it')

    await tid(p.page, 'passphrase-input').fill(PASS)
    await tid(p.page, 'login-button').click()
    await expect(tid(p.page, 'review-list')).toBeVisible()
    expect(p.page.url()).not.toContain(PASS)
    expect(await p.page.evaluate(() => JSON.stringify(localStorage))).not.toContain(PASS)

    const firstRow = p.page.locator('[data-song]').first()
    const id = await firstRow.getAttribute('data-song')
    await tid(p.page, `good-${id}`).click()
    await expect(tid(p.page, `status-${id}`)).toContainText(/good/i)
    // the next row's first control has focus
    const focused = await p.page.evaluate(() => document.activeElement?.closest('[data-song]')?.getAttribute('data-song'))
    expect(focused).not.toBe(id)

    await tid(p.page, 'status-filter-good').click()
    await expect(p.page).toHaveURL(/status=good/)
    await expect(tid(p.page, `row-${id}`)).toBeVisible()
    await p.page.reload()
    await expect(tid(p.page, `row-${id}`)).toBeVisible()
  } finally {
    await p.context.close()
  }
})

test('T59: axe finds no serious or critical issue on the review page in any theme', async ({ browser }) => {
  test.setTimeout(120_000)
  const p = await newPlayer(browser, 'R')
  try {
    await p.page.goto('/review')
    await expect(tid(p.page, 'login-button')).toBeVisible()
    for (const theme of THEMES) {
      await setTheme(p.page, theme)
      await axeScan(p.page, `review login ${theme}`)
    }
    await setTheme(p.page, 'bordeaux')
    await tid(p.page, 'passphrase-input').fill(PASS)
    await tid(p.page, 'login-button').click()
    await expect(tid(p.page, 'review-list')).toBeVisible()
    await tid(p.page, `edit-start-${await p.page.locator('[data-song]').first().getAttribute('data-song')}`).click()
    for (const theme of THEMES) {
      await setTheme(p.page, theme)
      await axeScan(p.page, `review list ${theme}`)
    }
  } finally {
    await p.context.close()
  }
})

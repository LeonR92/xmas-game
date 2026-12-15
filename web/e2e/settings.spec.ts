import { expect, test } from '@playwright/test'
import { newPlayer, setLanguage, setTheme, startGame, tid } from './helpers'

test('T54: one player changes theme and language, the other stays unchanged and the flow works', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  const b = await newPlayer(browser, 'B')
  await startGame(a, b, { first: 0 })
  await setTheme(a.page, 'neon')
  await setLanguage(a.page, 'hu')
  await expect(a.page.locator('html')).toHaveAttribute('data-theme', 'neon')
  await expect(b.page.locator('html')).toHaveAttribute('data-theme', 'bordeaux')
  await expect(b.page.locator('html')).toHaveAttribute('lang', 'en')

  await expect(tid(a.page, 'category-badge')).toContainText('Rajt')
  await expect(tid(b.page, 'category-badge')).toContainText('Start')
  await tid(b.page, 'judge-both').click()
  await expect(tid(a.page, 'reveal-card')).toBeVisible()
  await expect(tid(b.page, 'reveal-card')).toBeVisible()
  const title = await tid(a.page, 'reveal-title').innerText()
  expect(title).toBe(await tid(b.page, 'reveal-title').innerText())
  await tid(b.page, 'continue-button').click()
  // turn 2: Anna is the DJ and reads the judge buttons in Hungarian
  await expect(tid(b.page, 'listening')).toBeVisible()
  await expect(tid(a.page, 'judge-both')).toHaveText('Mindkettő jó')
  // choices stay after a reload on the same device
  await a.page.reload()
  await expect(a.page.locator('html')).toHaveAttribute('data-theme', 'neon')
  await expect(a.page.locator('html')).toHaveAttribute('lang', 'hu')
  await a.context.close()
  await b.context.close()
})

test('T73: the DJ sees exactly three judge buttons in German, English and Hungarian, the guesser none', async ({ browser }) => {
  const labels = {
    de: ['Beide richtig', 'Eines richtig', 'Keines richtig'],
    en: ['Both correct', 'One correct', 'None correct'],
    hu: ['Mindkettő jó', 'Az egyik jó', 'Egyik sem jó'],
  } as const
  const tags = { de: 'de-DE', en: 'en-GB', hu: 'hu-HU' } as const
  for (const language of ['de', 'en', 'hu'] as const) {
    const a = await newPlayer(browser, 'A')
    const b = await newPlayer(browser, 'B', { locale: tags[language] })
    try {
      await startGame(a, b, { first: 0 })
      await expect(b.page.locator('html')).toHaveAttribute('lang', language)
      await expect(b.page.locator('[data-testid^="judge-"]')).toHaveCount(3)
      await expect(b.page.locator('[data-testid^="judge-"]')).toHaveText([...labels[language]])
      await expect(a.page.locator('[data-testid^="judge-"]')).toHaveCount(0)
    } finally {
      await a.context.close()
      await b.context.close()
    }
  }
})

test('first load uses Bordeaux Christmas and the browser language', async ({ browser }) => {
  const de = await newPlayer(browser, 'D', { locale: 'de-DE' })
  await de.page.goto('/')
  await expect(de.page.locator('html')).toHaveAttribute('data-theme', 'bordeaux')
  await expect(de.page.locator('html')).toHaveAttribute('lang', 'de')
  await expect(tid(de.page, 'new-room-button')).toContainText('Neuer Raum')
  const fr = await newPlayer(browser, 'F', { locale: 'fr-FR' })
  await fr.page.goto('/')
  await expect(fr.page.locator('html')).toHaveAttribute('lang', 'en')
  await de.context.close()
  await fr.context.close()
})

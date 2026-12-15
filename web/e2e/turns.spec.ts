import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'
import { control, newPlayer, startGame, tid } from './helpers'

const en = JSON.parse(readFileSync(new URL('../i18n/locales/en.json', import.meta.url), 'utf8'))

test('T69: a turn goes straight to the clip, with no die, no category pick and no bet', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  const b = await newPlayer(browser, 'B')
  try {
    await startGame(a, b, { first: 0 })
    await expect(tid(a.page, 'listening')).toBeVisible()
    await expect(tid(b.page, 'judge-both')).toBeVisible()
    for (const page of [a.page, b.page]) {
      for (const id of ['roll-button', 'bet-button', 'bet-placed', 'cassette-count-0', 'blizzard-wait', 'next-stage-button']) {
        await expect(tid(page, id)).toHaveCount(0)
      }
    }
  } finally {
    await a.context.close()
    await b.context.close()
  }
})

test('T76: a move past square 30 stops on the tree, shows Rematch, and refuses a later judgement', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  const b = await newPlayer(browser, 'B')
  try {
    const code = await startGame(a, b, { first: 0 })
    await control(a.page, 'position', { code, seat: 0, position: 29 })
    await tid(b.page, 'judge-both').click()
    for (const page of [a.page, b.page]) {
      await expect(tid(page, 'winner')).toContainText('Anna')
      await expect(tid(page, 'rematch-button')).toBeVisible()
      await expect(page.locator('[data-testid^="judge-"]')).toHaveCount(0)
      await expect(tid(page, 'board-player-0')).toContainText('30')
    }
  } finally {
    await a.context.close()
    await b.context.close()
  }
})

test('T82: an answer that ends on a Gift box opens one card on both devices and announces it', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  const b = await newPlayer(browser, 'B')
  try {
    const code = await startGame(a, b, { first: 0 })
    await control(a.page, 'position', { code, seat: 0, position: 3 })
    await control(a.page, 'card', { code, card: 'sleigh_boost' })
    await tid(b.page, 'judge-none').click()
    // the reveal comes first, and no card is open yet
    await expect(tid(a.page, 'reveal-card')).toBeVisible()
    await expect(tid(a.page, 'gift-card')).toHaveCount(0)
    await tid(a.page, 'continue-button').click()
    for (const page of [a.page, b.page]) {
      await expect(tid(page, 'gift-title')).toHaveText(en.gift.cards.sleigh_boost.title)
      await expect(tid(page, 'live-region')).toContainText(en.gift.cards.sleigh_boost.title)
    }
    await tid(a.page, 'continue-button').click()
    await expect(tid(b.page, 'listening')).toBeVisible()
    // Sleigh boost moved Anna from 4 to 6
    await expect(tid(b.page, 'board-player-0')).toContainText('6')
  } finally {
    await a.context.close()
    await b.context.close()
  }
})

test('T86: Double dip shows a badge on both devices until a "both correct" or "one correct" uses it', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  const b = await newPlayer(browser, 'B')
  try {
    const code = await startGame(a, b, { first: 0 })
    await control(a.page, 'position', { code, seat: 0, position: 3 })
    await control(a.page, 'card', { code, card: 'double_dip' })
    await tid(b.page, 'judge-none').click()
    await tid(a.page, 'continue-button').click()
    await expect(tid(a.page, 'gift-card')).toBeVisible()
    await tid(a.page, 'continue-button').click() // ends the gift turn
    for (const page of [a.page, b.page]) await expect(tid(page, 'double-dip-0')).toBeVisible()
    // Ben's turn, then Anna again: "one correct" from square 4 moves 4 and the badge goes
    await tid(a.page, 'judge-none').click()
    await tid(b.page, 'continue-button').click()
    await tid(b.page, 'judge-one').click()
    for (const page of [a.page, b.page]) {
      await expect(tid(page, 'double-dip-0')).toHaveCount(0)
      await expect(tid(page, 'board-player-0')).toContainText('8')
    }
  } finally {
    await a.context.close()
    await b.context.close()
  }
})

test('T88: Encore keeps the same guesser and DJ for the next turn', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  const b = await newPlayer(browser, 'B')
  try {
    const code = await startGame(a, b, { first: 0 })
    await control(a.page, 'position', { code, seat: 0, position: 3 })
    await control(a.page, 'card', { code, card: 'encore' })
    await tid(b.page, 'judge-none').click()
    await tid(a.page, 'continue-button').click()
    await expect(tid(a.page, 'gift-title')).toHaveText(en.gift.cards.encore.title)
    await tid(a.page, 'continue-button').click()
    await expect(tid(a.page, 'turn-banner')).toContainText('Turn 2')
    await expect(tid(a.page, 'role-badge')).toHaveText(en.roles.guesser)
    await expect(tid(b.page, 'role-badge')).toHaveText(en.roles.dj)
    await tid(b.page, 'judge-none').click()
    await tid(a.page, 'continue-button').click()
    await expect(tid(a.page, 'role-badge')).toHaveText(en.roles.dj)
    await expect(tid(b.page, 'role-badge')).toHaveText(en.roles.guesser)
  } finally {
    await a.context.close()
    await b.context.close()
  }
})

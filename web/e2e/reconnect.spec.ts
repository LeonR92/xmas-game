import { expect, test } from '@playwright/test'
import { control, newPlayer, snapshot, startGame, tid } from './helpers'

test('T7: a reload in the middle of a turn returns to the same seat and state', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  const b = await newPlayer(browser, 'B')
  const code = await startGame(a, b, { first: 0, dice: [1] })
  await tid(a.page, 'roll-button').click()
  await tid(a.page, 'bet-button').click()
  await expect(tid(b.page, 'bet-placed')).toBeVisible()
  await tid(b.page, 'play-button').click()
  await expect(tid(a.page, 'listening')).toBeVisible()
  await expect(tid(b.page, 'judge-correct')).toBeVisible()

  const before = { a: await snapshot(a.page), b: await snapshot(b.page) }
  expect(before.a.role).not.toBe(before.b.role)
  expect(before.a.category).toBeTruthy()
  expect(before.a.bet).toBe(true)

  await a.page.reload()
  await b.page.reload()
  await expect(tid(a.page, 'listening')).toBeVisible()
  await expect(tid(b.page, 'judge-correct')).toBeVisible()
  expect(await snapshot(a.page)).toEqual(before.a)
  expect(await snapshot(b.page)).toEqual(before.b)
  expect(a.page.url()).toContain(`/room/${code}`)
  await a.context.close()
  await b.context.close()
})

test('T7: an intro sprint stage survives a reload', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  const b = await newPlayer(browser, 'B')
  // square 5 is Intro sprint
  await startGame(a, b, { first: 0, dice: [5] })
  await tid(a.page, 'roll-button').click()
  await expect(tid(b.page, 'play-button')).toBeVisible()
  await tid(b.page, 'play-button').click()
  await expect(tid(b.page, 'next-stage-button')).toBeVisible()
  await tid(b.page, 'next-stage-button').click()
  await expect(tid(b.page, 'stage-label')).toContainText('2')
  await expect(tid(a.page, 'stage-label')).toContainText('2')

  await a.page.reload()
  await b.page.reload()
  await expect(tid(a.page, 'stage-label')).toContainText('2')
  await expect(tid(b.page, 'stage-label')).toContainText('2')
  await expect(tid(b.page, 'judge-correct')).toBeVisible()
  await expect(tid(b.page, 'judge-wrong')).toHaveCount(0)
  await a.context.close()
  await b.context.close()
})

test('T8: a dropped network reconnects alone and shows what the other player did', async ({ browser }) => {
  const a = await newPlayer(browser, 'A') // DJ this game
  const b = await newPlayer(browser, 'B') // guesser
  await startGame(a, b, { first: 1, dice: [1] })
  await expect(tid(b.page, 'roll-button')).toBeVisible()
  await expect(tid(a.page, 'role-badge')).toHaveText(/DJ/)

  await a.context.setOffline(true)
  await a.page.request.post('/__e2e/drop?client=A').catch(() => undefined)
  await expect(tid(a.page, 'connection-banner')).toBeVisible()
  // Ben does not need to do anything to reconnect; he sees that Anna is offline
  await expect(tid(b.page, 'peer-offline')).toBeVisible()

  await tid(b.page, 'roll-button').click()
  await tid(b.page, 'bet-button').click()
  await expect(tid(b.page, 'bet-placed')).toBeVisible()

  await a.context.setOffline(false)
  await expect(tid(a.page, 'play-button')).toBeVisible({ timeout: 30_000 })
  await expect(tid(a.page, 'bet-placed')).toBeVisible()
  await expect(tid(a.page, 'connection-banner')).toHaveCount(0)
  await expect(tid(b.page, 'peer-offline')).toHaveCount(0)
  await a.context.close()
  await b.context.close()
})

test('a third device is refused with a clear message and a bad code is "not found"', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  const b = await newPlayer(browser, 'B')
  const code = await startGame(a, b)
  const c = await newPlayer(browser, 'C')
  await c.page.goto('/')
  await tid(c.page, 'name-input').fill('Cleo')
  await tid(c.page, 'code-input').fill(code)
  await tid(c.page, 'join-button').click()
  await expect(tid(c.page, 'form-error')).toHaveText(/full/i)
  await tid(c.page, 'code-input').fill('ZZZZ')
  await tid(c.page, 'join-button').click()
  await expect(tid(c.page, 'form-error')).toHaveText(/not found/i)
  await control(a.page, 'dice', { values: [] })
  for (const p of [a, b, c]) await p.context.close()
})

import { expect, test } from '@playwright/test'
import { newPlayer, snapshot, startGame, tid } from './helpers'

test('T7: a reload in the middle of a turn returns to the same seat and state', async ({ browser }) => {
  const a = await newPlayer(browser, 'A')
  const b = await newPlayer(browser, 'B')
  const code = await startGame(a, b, { first: 0 })
  await tid(b.page, 'play-button').click()
  await expect(tid(a.page, 'listening')).toBeVisible()
  await expect(tid(b.page, 'judge-both')).toBeVisible()

  const before = { a: await snapshot(a.page), b: await snapshot(b.page) }
  expect(before.a.role).not.toBe(before.b.role)
  expect(before.a.category).toBeTruthy()

  await a.page.reload()
  await b.page.reload()
  await expect(tid(a.page, 'listening')).toBeVisible()
  await expect(tid(b.page, 'judge-both')).toBeVisible()
  expect(await snapshot(a.page)).toEqual(before.a)
  expect(await snapshot(b.page)).toEqual(before.b)
  expect(a.page.url()).toContain(`/room/${code}`)
  await a.context.close()
  await b.context.close()
})

test('T8: a dropped network reconnects alone and shows what the other player did', async ({ browser }) => {
  const a = await newPlayer(browser, 'A') // guesser this game
  const b = await newPlayer(browser, 'B') // DJ
  await startGame(a, b, { first: 0 })
  await expect(tid(a.page, 'listening')).toBeVisible()
  await expect(tid(b.page, 'role-badge')).toHaveText(/DJ/)

  await a.context.setOffline(true)
  await a.page.request.post('/__e2e/drop?client=A').catch(() => undefined)
  await expect(tid(a.page, 'connection-banner')).toBeVisible()
  // Ben does not need to do anything to reconnect; he sees that Anna is offline
  await expect(tid(b.page, 'peer-offline')).toBeVisible()

  await tid(b.page, 'judge-one').click()
  await expect(tid(b.page, 'reveal-card')).toBeVisible()

  await a.context.setOffline(false)
  await expect(tid(a.page, 'reveal-card')).toBeVisible({ timeout: 30_000 })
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
  for (const p of [a, b, c]) await p.context.close()
})

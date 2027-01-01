import { describe, expect, it } from 'vitest'
import { byId, mountApp, openGame, settle, t } from '../support/harness'
import { clip, reveal } from '../support/states'
import { RULES } from '~/utils/rules'

const guesserClip = (over = {}) => clip('guesser', { allowed_actions: ['give_up'], ...over })

describe('the guesser can give up (R1)', () => {
  it('sends give_up with the turn on one tap, without a question', async () => {
    const { wrapper, socket } = await openGame(guesserClip({ turn: 4 }))
    expect(byId(wrapper, 'listening').exists()).toBe(true)
    await byId(wrapper, 'give-up-button').trigger('click')
    await byId(wrapper, 'give-up-button').trigger('click')
    expect(socket.messages('give_up')).toEqual([{ type: 'give_up', turn: 4 }])
    expect(byId(wrapper, 'listening').exists()).toBe(true)
  })

  it('the DJ never sees the button', async () => {
    const { wrapper } = await openGame(clip('dj'))
    expect(byId(wrapper, 'give-up-button').exists()).toBe(false)
  })

  it.each(['guesser', 'dj'] as const)('the %s sees the result "Gave up"', async (role) => {
    const { wrapper } = await openGame(reveal(role, { result: { result: 'gave_up', steps: 1, start: 3, end: 4 } }))
    expect(byId(wrapper, 'reveal-result').text()).toContain(t('reveal.results.gave_up'))
    expect(byId(wrapper, 'reveal-result').text()).not.toContain(t('reveal.results.none'))
  })
})

describe('texts and rules in all languages (R5)', () => {
  it.each([['en', 'Give up'], ['de', 'Aufgeben'], ['hu', 'Feladom']])('is translated in %s', async (language, giveUp) => {
    localStorage.setItem('xmas-lang', language)
    const { wrapper } = await openGame(guesserClip())
    expect(byId(wrapper, 'give-up-button').text()).toBe(giveUp)
  })

  it('the rules explain giving up with the step number from the rules constant', async () => {
    const original = RULES.scoring.none
    RULES.scoring.none = 41
    const wrapper = await mountApp('/')
    await byId(wrapper, 'rules-button').trigger('click')
    await settle()
    const text = document.querySelector('[data-testid="rules-give-up"]')?.textContent ?? ''
    RULES.scoring.none = original
    expect(text).toContain('give up')
    expect(text).toContain('41')
  })
})

import { describe, expect, it } from 'vitest'
import { byId, openGame, push, t } from '../support/harness'
import { asDj, clip, makeState, player, reveal, SONG } from '../support/states'
import { RULES } from '~/utils/rules'

const OLD_TESTIDS = ['roll-button', 'bet-button', 'bet-placed', 'blizzard-wait', 'last-roll', 'stage-label', 'next-stage-button']

describe('a turn goes straight to the clip (T69, R3)', () => {
  it.each(['guesser', 'dj'] as const)('the %s sees the clip screen and none of the removed controls', async (role) => {
    const { wrapper } = await openGame(clip(role))
    expect(byId(wrapper, role === 'guesser' ? 'listening' : 'dj-panel').exists()).toBe(true)
    for (const id of OLD_TESTIDS) expect(byId(wrapper, id).exists(), id).toBe(false)
    expect(wrapper.find('[data-testid^="cassette-count"]').exists()).toBe(false)
    expect(wrapper.find('[data-art="dice"]').exists()).toBe(false)
  })

  it('shows the badge of the square the turn starts on', async () => {
    const song = await openGame(clip('guesser'))
    expect(byId(song.wrapper, 'category-badge').text()).toContain(t('categories.song'))
    const xmas = await openGame(clip('guesser', { square_category: 'christmas_bonus' }))
    expect(byId(xmas.wrapper, 'category-badge').text()).toContain(t('categories.christmas_bonus'))
  })

  it('each role sees only its own controls (T13)', async () => {
    const guesser = await openGame(clip('guesser'))
    expect(byId(guesser.wrapper, 'role-badge').text()).toBe(t('roles.guesser'))
    expect(byId(guesser.wrapper, 'turn-banner').text()).toContain('Anna')
    expect(byId(guesser.wrapper, 'listening').exists()).toBe(true)
    expect(byId(guesser.wrapper, 'play-button').exists()).toBe(false)
    expect(byId(guesser.wrapper, 'judge-both').exists()).toBe(false)
    expect(byId(guesser.wrapper, 'player-host').exists()).toBe(false)
    const dj = await openGame(clip('dj'))
    expect(byId(dj.wrapper, 'role-badge').text()).toBe(t('roles.dj'))
    expect(byId(dj.wrapper, 'play-button').exists()).toBe(true)
    expect(byId(dj.wrapper, 'listening').exists()).toBe(false)
  })
})

describe('the DJ judges with three buttons (T73, T78)', () => {
  it('shows exactly Both, One and None, and sends the result', async () => {
    const { wrapper, socket } = await openGame(clip('dj', { turn: 7 }))
    const buttons = wrapper.findAll('[data-testid^="judge-"]')
    expect(buttons.map((b) => b.attributes('data-testid'))).toEqual(['judge-both', 'judge-one', 'judge-none'])
    expect(buttons.map((b) => b.text())).toEqual([t('judge.both'), t('judge.one'), t('judge.none')])
    await byId(wrapper, 'judge-one').trigger('click')
    expect(socket.messages('judge')).toEqual([{ type: 'judge', turn: 7, result: 'one' }])
  })

  it.each([
    ['de', 'Beide richtig', 'Eines richtig', 'Keines richtig'],
    ['hu', 'Mindkettő jó', 'Az egyik jó', 'Egyik sem jó'],
    ['en', 'Both correct', 'One correct', 'None correct'],
  ])('shows the translated labels in %s', async (language, both, one, none) => {
    localStorage.setItem('xmas-lang', language)
    const { wrapper } = await openGame(clip('dj'))
    expect(byId(wrapper, 'judge-both').text()).toBe(both)
    expect(byId(wrapper, 'judge-one').text()).toBe(one)
    expect(byId(wrapper, 'judge-none').text()).toBe(none)
  })

  it('the guesser sees no judge button', async () => {
    const { wrapper } = await openGame(clip('guesser'))
    expect(wrapper.findAll('[data-testid^="judge-"]')).toHaveLength(0)
  })

  it('blocks a double click on a judge button', async () => {
    const { wrapper, socket } = await openGame(clip('dj', { turn: 2 }))
    const button = byId(wrapper, 'judge-both')
    await button.trigger('click')
    await button.trigger('click')
    expect(socket.messages('judge')).toHaveLength(1)
  })
})

describe('Double dip badge (T86, G8)', () => {
  it('shows the badge next to the player on both devices until it is used', async () => {
    const state = clip('guesser')
    state.players[0]!.double_dip = true
    for (const view of [state, asDj(state)]) {
      const { wrapper, socket } = await openGame(view)
      expect(byId(wrapper, 'double-dip-0').text()).toContain(t('game.doubleDip'))
      expect(byId(wrapper, 'double-dip-1').exists()).toBe(false)
      const used = clip('guesser')
      await push(socket, used)
      expect(byId(wrapper, 'double-dip-0').exists()).toBe(false)
    }
  })
})

describe('no cassettes (T81, D29)', () => {
  it('shows no cassette count and no bet in any phase', async () => {
    for (const state of [clip('guesser'), clip('dj'), reveal('guesser')]) {
      const { wrapper } = await openGame(state)
      expect(wrapper.find('[data-testid^="cassette"]').exists()).toBe(false)
      expect(wrapper.text()).not.toMatch(/cassette bet|Bet a cassette/i)
    }
  })
})

describe('reveal (T17, T80, R5)', () => {
  it('shows title, artist, year and the move result on both devices', async () => {
    for (const role of ['guesser', 'dj'] as const) {
      const { wrapper } = await openGame(reveal(role))
      expect(byId(wrapper, 'reveal-title').text()).toBe(SONG.title)
      expect(byId(wrapper, 'reveal-artist').text()).toBe(SONG.artist)
      expect(byId(wrapper, 'reveal-year').text()).toBe('1982')
      expect(byId(wrapper, 'reveal-result').text()).toContain(t('reveal.results.both'))
      expect(byId(wrapper, 'reveal-result').text()).toContain('3')
      expect(byId(wrapper, 'continue-button').exists()).toBe(true)
    }
  })

  it.each(['both', 'one', 'none'] as const)('names the result %s', async (result) => {
    const { wrapper } = await openGame(reveal('guesser', { result: { result, steps: 1, start: 3, end: 4 } }))
    expect(byId(wrapper, 'reveal-result').text()).toContain(t(`reveal.results.${result}`))
  })

  it('never shows song data to the guesser before the reveal', async () => {
    const { wrapper } = await openGame(clip('guesser'))
    const html = wrapper.html()
    for (const secret of [SONG.title, SONG.artist, '1982', SONG.video_id, 'music.youtube.com']) {
      expect(html).not.toContain(secret)
    }
  })

  it('Continue sends continue with the turn', async () => {
    const { wrapper, socket } = await openGame(reveal('dj', { turn: 9 }))
    await byId(wrapper, 'continue-button').trigger('click')
    expect(socket.messages('continue')).toEqual([{ type: 'continue', turn: 9 }])
  })

  it('shows the "no songs left" notice with a Continue button (G18)', async () => {
    const { wrapper, socket } = await openGame(
      makeState({ phase: 'reveal', notice: 'no_songs', allowed_actions: ['continue'], turn: 3 }),
    )
    expect(byId(wrapper, 'notice').text()).toBe(t('notices.no_songs'))
    await byId(wrapper, 'continue-button').trigger('click')
    expect(socket.messages('continue')).toEqual([{ type: 'continue', turn: 3 }])
  })
})

describe('gift card (T82, T90, R17)', () => {
  it.each(['sleigh_boost', 'double_dip', 'encore'] as const)('shows %s on both devices and Continue ends the turn', async (card) => {
    for (const role of ['guesser', 'dj'] as const) {
      const state = makeState({ phase: 'gift', gift_card: card, allowed_actions: ['continue'], turn: 6 })
      const { wrapper, socket } = await openGame(role === 'dj' ? asDj(state) : state)
      expect(byId(wrapper, 'gift-title').text()).toBe(t(`gift.cards.${card}.title`))
      const text = byId(wrapper, 'gift-card').text()
      expect(text).not.toContain('{')
      const description = t(`gift.cards.${card}.description`)
      expect(description.length).toBeGreaterThan(10)
      if (card !== 'sleigh_boost') expect(text).toContain(description)
      await byId(wrapper, 'continue-button').trigger('click')
      expect(socket.messages('continue')).toEqual([{ type: 'continue', turn: 6 }])
    }
  })

  it('takes the Sleigh boost distance from the rules constant', async () => {
    const { wrapper } = await openGame(makeState({ phase: 'gift', gift_card: 'sleigh_boost', allowed_actions: ['continue'] }))
    expect(byId(wrapper, 'gift-card').text()).toContain(String(RULES.sleighBoost))
  })
})

describe('game over and rematch (T32, T76, R12)', () => {
  const over = (role: 'guesser' | 'dj', extra: Partial<ReturnType<typeof makeState>> = {}) => {
    const state = makeState({
      phase: 'game_over',
      winner: 0,
      allowed_actions: ['rematch'],
      turn: 12,
      players: [player(0, 'Anna', 30, 'tree'), player(1, 'Ben', 20, 'song')],
      ...extra,
    })
    return role === 'dj' ? asDj(state) : state
  }

  it('shows the winner and a Rematch button on both devices', async () => {
    for (const role of ['guesser', 'dj'] as const) {
      const { wrapper } = await openGame(over(role))
      expect(byId(wrapper, 'winner').text()).toContain('Anna')
      expect(byId(wrapper, 'rematch-button').exists()).toBe(true)
      expect(byId(wrapper, 'judge-both').exists()).toBe(false)
    }
  })

  it('sends rematch without a turn and then waits for the other player', async () => {
    const { wrapper, socket } = await openGame(over('guesser'))
    await byId(wrapper, 'rematch-button').trigger('click')
    expect(socket.messages('rematch')).toEqual([{ type: 'rematch' }])
    await push(socket, over('guesser', { allowed_actions: [], rematch: [0] }))
    expect(byId(wrapper, 'rematch-button').exists()).toBe(false)
    expect(byId(wrapper, 'rematch-waiting').text()).toContain('Ben')
  })

  it('shows the song of the winning turn at game over for the guesser', async () => {
    const { wrapper } = await openGame(
      over('guesser', {
        song: { title: 'Africa', artist: 'Toto', year: 1982 },
        result: { result: 'both', steps: 2, start: 28, end: 30 },
      }),
    )
    expect(byId(wrapper, 'reveal-title').text()).toBe('Africa')
  })

  it('shows the new game after both players chose rematch', async () => {
    const { wrapper, socket } = await openGame(over('guesser'))
    await push(socket, clip('guesser', { turn: 1 }))
    expect(byId(wrapper, 'winner').exists()).toBe(false)
    expect(byId(wrapper, 'listening').exists()).toBe(true)
  })
})

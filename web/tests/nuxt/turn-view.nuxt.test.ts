import { describe, expect, it } from 'vitest'
import { byId, openGame, push, t } from '../support/harness'
import { asDj, betting, clip, makeState, reveal, rollDj, rollGuesser, SONG } from '../support/states'

describe('each role sees only its own controls (T13, R3)', () => {
  it('guesser can roll, DJ cannot', async () => {
    const guesser = await openGame(rollGuesser())
    expect(byId(guesser.wrapper, 'roll-button').exists()).toBe(true)
    expect(byId(guesser.wrapper, 'role-badge').text()).toBe(t('roles.guesser'))
    expect(byId(guesser.wrapper, 'turn-banner').text()).toContain('Anna')

    const dj = await openGame(rollDj())
    expect(byId(dj.wrapper, 'roll-button').exists()).toBe(false)
    expect(byId(dj.wrapper, 'role-badge').text()).toBe(t('roles.dj'))
    expect(dj.wrapper.text()).toContain(t('game.waitingForRoll').replace('{name}', 'Anna'))
  })

  it('roll sends the action with the turn number and blocks a double click', async () => {
    const { wrapper, socket } = await openGame(makeState({ turn: 4 }))
    const button = byId(wrapper, 'roll-button')
    await button.trigger('click')
    await button.trigger('click')
    expect(socket.messages('roll')).toEqual([{ type: 'roll', turn: 4 }])
    expect(button.attributes('disabled')).toBeDefined()
  })

  it('shows the last roll and the category of the new square', async () => {
    const { wrapper } = await openGame(betting('guesser'))
    expect(byId(wrapper, 'category-badge').text()).toContain(t('categories.artist'))
    expect(byId(wrapper, 'last-roll').text()).toContain('3')
  })

  it('DJ sees the Play control, guesser sees the listening screen with no controls (R5)', async () => {
    const dj = await openGame(betting('dj'))
    expect(byId(dj.wrapper, 'play-button').exists()).toBe(true)
    const guesser = await openGame(clip('guesser'))
    expect(byId(guesser.wrapper, 'listening').exists()).toBe(true)
    expect(byId(guesser.wrapper, 'play-button').exists()).toBe(false)
    expect(byId(guesser.wrapper, 'judge-correct').exists()).toBe(false)
    expect(byId(guesser.wrapper, 'player-host').exists()).toBe(false)
  })

  it('judge buttons come from judge_options and send the result', async () => {
    const { wrapper, socket } = await openGame(
      clip('dj', { category: 'year', judge_options: ['exact', 'within_one', 'wrong'], turn: 7 }),
    )
    expect(byId(wrapper, 'judge-exact').exists()).toBe(true)
    expect(byId(wrapper, 'judge-within_one').exists()).toBe(true)
    expect(byId(wrapper, 'judge-wrong').exists()).toBe(true)
    expect(byId(wrapper, 'judge-correct').exists()).toBe(false)
    await byId(wrapper, 'judge-within_one').trigger('click')
    expect(socket.messages('judge')).toEqual([{ type: 'judge', turn: 7, result: 'within_one' }])
  })
})

describe('cassette bet (T30, R10)', () => {
  it('hides the bet when the guesser has no cassette', async () => {
    const state = betting('guesser', { allowed_actions: [] })
    state.players[0]!.cassettes = 0
    const { wrapper } = await openGame(state)
    expect(byId(wrapper, 'bet-button').exists()).toBe(false)
  })

  it('shows the bet with one cassette and sends bet amount 1', async () => {
    const state = betting('guesser', { turn: 5 })
    state.players[0]!.cassettes = 1
    const { wrapper, socket } = await openGame(state)
    await byId(wrapper, 'bet-button').trigger('click')
    expect(socket.messages('bet')).toEqual([{ type: 'bet', turn: 5, amount: 1 }])
  })

  it('shows the placed bet and no bet button after the bet', async () => {
    const { wrapper, socket } = await openGame(betting('guesser'))
    await push(socket, betting('guesser', { bet: true, allowed_actions: [] }))
    expect(byId(wrapper, 'bet-button').exists()).toBe(false)
    expect(byId(wrapper, 'bet-placed').exists()).toBe(true)
  })

  it('hides cassettes entirely when the game runs without them', async () => {
    const { wrapper } = await openGame(betting('guesser', { cassettes_enabled: false, allowed_actions: [] }))
    expect(byId(wrapper, 'cassette-count-0').exists()).toBe(false)
  })

  it('shows the DJ that the guesser bet a cassette', async () => {
    const { wrapper } = await openGame(betting('dj', { bet: true }))
    expect(byId(wrapper, 'bet-placed').exists()).toBe(true)
  })
})

describe('Blizzard (T31, R11)', () => {
  const blizzard = (role: 'guesser' | 'dj') => {
    const state = makeState({
      phase: 'blizzard_pick',
      square_category: 'blizzard',
      allowed_actions: role === 'dj' ? ['choose_category'] : [],
      blizzard_options: role === 'dj' ? ['artist', 'title', 'year', 'intro_sprint'] : null,
      turn: 3,
    })
    return role === 'dj' ? asDj(state) : state
  }

  it('DJ chooses from four categories and the choice is sent', async () => {
    const { wrapper, socket } = await openGame(blizzard('dj'))
    for (const category of ['artist', 'title', 'year', 'intro_sprint']) {
      expect(byId(wrapper, `blizzard-option-${category}`).exists()).toBe(true)
    }
    expect(byId(wrapper, 'blizzard-option-gift_box').exists()).toBe(false)
    expect(byId(wrapper, 'blizzard-option-christmas_bonus').exists()).toBe(false)
    await byId(wrapper, 'blizzard-option-year').trigger('click')
    expect(socket.messages('choose_category')).toEqual([{ type: 'choose_category', turn: 3, category: 'year' }])
  })

  it('guesser can not choose and waits for the DJ', async () => {
    const { wrapper } = await openGame(blizzard('guesser'))
    expect(byId(wrapper, 'blizzard-option-artist').exists()).toBe(false)
    expect(byId(wrapper, 'blizzard-wait').text()).toContain('Ben')
  })
})

describe('reveal (T17, R5)', () => {
  it('shows title, artist, year and the move result on both devices', async () => {
    for (const role of ['guesser', 'dj'] as const) {
      const { wrapper } = await openGame(reveal(role))
      expect(byId(wrapper, 'reveal-title').text()).toBe(SONG.title)
      expect(byId(wrapper, 'reveal-artist').text()).toBe(SONG.artist)
      expect(byId(wrapper, 'reveal-year').text()).toBe('1982')
      expect(byId(wrapper, 'reveal-result').text()).toContain('2')
      expect(byId(wrapper, 'continue-button').exists()).toBe(true)
    }
  })

  it('shows that a bet cassette was lost', async () => {
    const { wrapper } = await openGame(
      reveal('guesser', { result: { result: 'wrong', steps: 0, start: 3, end: 3, cassette_lost: true } }),
    )
    expect(byId(wrapper, 'reveal-result').text()).toContain(t('reveal.cassetteLost'))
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

  it('shows the "no songs left" notice (G18)', async () => {
    const { wrapper } = await openGame(makeState({ notice: 'no_songs' }))
    expect(byId(wrapper, 'notice').text()).toBe(t('notices.no_songs'))
  })
})

describe('gift card (R17)', () => {
  it('shows the card on both devices and Continue ends the turn', async () => {
    for (const role of ['guesser', 'dj'] as const) {
      const state = makeState({ phase: 'gift', gift_card: 'slippery_ice', allowed_actions: ['continue'], turn: 6 })
      const { wrapper, socket } = await openGame(role === 'dj' ? asDj(state) : state)
      expect(byId(wrapper, 'gift-title').text()).toBe(t('gift.cards.slippery_ice.title'))
      expect(byId(wrapper, 'gift-card').text()).toContain(t('gift.cards.slippery_ice.description'))
      await byId(wrapper, 'continue-button').trigger('click')
      expect(socket.messages('continue')).toEqual([{ type: 'continue', turn: 6 }])
    }
  })
})

describe('game over and rematch (T32, R12)', () => {
  const over = (role: 'guesser' | 'dj', over: Partial<ReturnType<typeof makeState>> = {}) => {
    const state = makeState({
      phase: 'game_over',
      winner: 0,
      allowed_actions: ['rematch'],
      turn: 12,
      players: [
        { seat: 0, name: 'Anna', connected: true, position: 30, square_category: 'tree', cassettes: 2, double_dip: false },
        { seat: 1, name: 'Ben', connected: true, position: 20, square_category: 'artist', cassettes: 3, double_dip: false },
      ],
      ...over,
    })
    return role === 'dj' ? asDj(state) : state
  }

  it('shows the winner and a Rematch button on both devices', async () => {
    for (const role of ['guesser', 'dj'] as const) {
      const { wrapper } = await openGame(over(role))
      expect(byId(wrapper, 'winner').text()).toContain('Anna')
      expect(byId(wrapper, 'rematch-button').exists()).toBe(true)
      expect(byId(wrapper, 'roll-button').exists()).toBe(false)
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
      over('guesser', { song: { title: 'Africa', artist: 'Toto', year: 1982 }, result: { result: 'correct', steps: 2, start: 28, end: 30, cassette_lost: false } }),
    )
    expect(byId(wrapper, 'reveal-title').text()).toBe('Africa')
  })

  it('shows the new game after both players chose rematch', async () => {
    const { wrapper, socket } = await openGame(over('guesser'))
    await push(socket, makeState({ turn: 1 }))
    expect(byId(wrapper, 'winner').exists()).toBe(false)
    expect(byId(wrapper, 'roll-button').exists()).toBe(true)
  })
})

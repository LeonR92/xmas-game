import { describe, expect, it } from 'vitest'
import { byId, openGame, push, settle, t } from '../support/harness'
import { asDj, clip, makeState, player, reveal } from '../support/states'
import type { StateView } from '../../app/types/game'

const AFRICA = { title: 'Africa', artist: 'Toto', year: 1982, url: 'https://music.youtube.com/watch?v=a' }
const TAKE_ON_ME = { title: 'Take On Me', artist: 'a-ha', year: 1985, url: 'https://music.youtube.com/watch?v=b' }

const revealed = (role: 'guesser' | 'dj', over: Partial<StateView> = {}) =>
  reveal(role, { allowed_actions: ['continue', 'like'], ...over })

function over(extra: Partial<StateView> = {}) {
  return makeState({
    phase: 'game_over',
    winner: 0,
    allowed_actions: ['rematch', 'like'],
    turn: 8,
    players: [player(0, 'Anna', 30, 'tree'), player(1, 'Ben', 20, 'song')],
    song: { title: 'Africa', artist: 'Toto', year: 1982 },
    result: { result: 'one', steps: 2, start: 28, end: 30 },
    ...extra,
  })
}

describe('the heart on the revealed song (R3)', () => {
  it.each(['guesser', 'dj'] as const)('sends the wanted state for the %s and shows it', async (role) => {
    const { wrapper, socket } = await openGame(revealed(role, { turn: 5 }))
    const heart = () => byId(wrapper, 'like-button')
    expect(heart().attributes('aria-pressed')).toBe('false')
    expect(heart().text()).toBe(t('reveal.like'))
    const outline = heart().html()
    await heart().trigger('click')
    expect(socket.messages('like')).toEqual([{ type: 'like', turn: 5, liked: true }])
    await push(socket, revealed(role, { turn: 5, liked: true }))
    expect(heart().attributes('aria-pressed')).toBe('true')
    expect(outline).not.toContain('heart-solid')
    expect(heart().html()).toContain('heart-solid')
    await heart().trigger('click')
    expect(socket.messages('like')[1]).toEqual({ type: 'like', turn: 5, liked: false })
  })

  it('does not block Continue', async () => {
    const { wrapper, socket } = await openGame(revealed('guesser', { turn: 5 }))
    await byId(wrapper, 'like-button').trigger('click')
    await byId(wrapper, 'continue-button').trigger('click')
    expect(socket.messages('continue')).toHaveLength(1)
  })

  it('shows an error and stays empty when the connection is gone', async () => {
    const { wrapper, socket } = await openGame(revealed('guesser'))
    socket.readyState = 3 // closed, and the app was not told yet
    await byId(wrapper, 'like-button').trigger('click')
    expect(byId(wrapper, 'action-error').text()).toBe(t('errors.network'))
    expect(byId(wrapper, 'like-button').attributes('aria-pressed')).toBe('false')
    expect(socket.messages('like')).toEqual([])
  })

  it('is not shown while the song plays or on a turn without a song', async () => {
    for (const state of [
      clip('guesser', { allowed_actions: ['give_up'] }),
      clip('dj'),
      makeState({ phase: 'reveal', notice: 'no_songs', allowed_actions: ['continue'] }),
    ]) {
      const { wrapper } = await openGame(state)
      expect(byId(wrapper, 'like-button').exists()).toBe(false)
    }
  })

  it('is on the final song too', async () => {
    const { wrapper } = await openGame(over({ liked: true }))
    expect(byId(wrapper, 'like-button').attributes('aria-pressed')).toBe('true')
  })
})

describe('the liked songs at the end (R4)', () => {
  it('lists title, artist, year and a named link in the order given', async () => {
    for (const state of [over({ liked_songs: [TAKE_ON_ME, AFRICA] }), asDj(over({ liked_songs: [TAKE_ON_ME, AFRICA] }))]) {
      const { wrapper } = await openGame(state)
      const rows = wrapper.findAll('[data-testid="liked-song"]')
      expect(rows).toHaveLength(2)
      for (const [row, song] of [[rows[0]!, TAKE_ON_ME], [rows[1]!, AFRICA]] as const) {
        for (const text of [song.title, song.artist, String(song.year)]) expect(row.text()).toContain(text)
        const link = row.find('a')
        expect(link.attributes('href')).toBe(song.url)
        expect(link.attributes('target')).toBe('_blank')
        expect(link.attributes('aria-label')).toContain(song.title)
      }
    }
  })

  it('shows one short line without likes, and follows a like at once', async () => {
    const { wrapper, socket } = await openGame(over())
    expect(byId(wrapper, 'liked-empty').text()).toBe(t('liked.empty'))
    await push(socket, over({ liked: true, liked_songs: [AFRICA] }))
    expect(byId(wrapper, 'liked-empty').exists()).toBe(false)
    expect(wrapper.findAll('[data-testid="liked-song"]')).toHaveLength(1)
  })

  it.each(['guesser', 'dj'] as const)('the %s can open the list while the song plays', async (role) => {
    const { wrapper, socket } = await openGame(clip(role, { liked_songs: [TAKE_ON_ME, AFRICA] }))
    const button = byId(wrapper, 'liked-button')
    expect(button.text()).toBe('2')
    expect(button.attributes('aria-label')).toContain(t('liked.title'))
    const sent = socket.sent.length
    await button.trigger('click')
    await settle()
    const rows = [...document.querySelectorAll('[role="dialog"] [data-testid="liked-song"]')]
    expect(rows.map((row) => row.querySelector('p')?.textContent)).toEqual(['Take On Me', 'Africa'])
    expect(socket.sent.length).toBe(sent)
  })

  it.each([
    ['en', 'Your liked songs', 'Like this song'],
    ['de', 'Deine Lieblingssongs', 'Gefällt mir'],
    ['hu', 'Kedvenc dalaid', 'Tetszik'],
  ])('is translated in %s', async (language, title, like) => {
    localStorage.setItem('xmas-lang', language)
    const { wrapper } = await openGame(over())
    expect(byId(wrapper, 'liked-songs').find('h2').text()).toBe(title)
    expect(byId(wrapper, 'like-button').text()).toBe(like)
  })
})

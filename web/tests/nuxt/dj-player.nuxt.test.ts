import { describe, expect, it, vi } from 'vitest'
import { FakePlayer } from '../support/fakeYoutube'
import { byId, openGame, push, settle, t } from '../support/harness'
import { betting, clip } from '../support/states'

async function openDj(state = betting('dj', { turn: 2 })) {
  const game = await openGame(state)
  await settle()
  return { ...game, player: FakePlayer.last() }
}

describe('DJ clip control (R6)', () => {
  it('creates a covered, unfocusable player with the song video (T19)', async () => {
    const { wrapper, player } = await openDj()
    expect(player.options.videoId).toBe('FTQbiNvZqaY')
    expect(player.iframe.getAttribute('tabindex')).toBe('-1')
    expect(player.iframe.style.pointerEvents).toBe('none')
    expect(player.iframe.getAttribute('aria-hidden')).toBe('true')
    expect(player.options.playerVars).toMatchObject({ controls: 0, disablekb: 1, playsinline: 1 })
    const overlay = byId(wrapper, 'deck-overlay')
    const host = byId(wrapper, 'player-host')
    expect(overlay.exists()).toBe(true)
    // the player fills the same box as the overlay, and the overlay is stacked above it
    expect(host.classes()).toEqual(expect.arrayContaining(['absolute', 'inset-0', 'z-0']))
    expect(overlay.classes()).toEqual(expect.arrayContaining(['relative', 'z-10']))
    expect(overlay.element.parentElement).toBe(host.element.parentElement)
    // the game's own controls are on the overlay (G45)
    expect(overlay.find('[data-testid="play-button"]').exists()).toBe(true)
  })

  it('a tap on the overlay never reaches the player (T19)', async () => {
    const { wrapper, player } = await openDj()
    const reached = vi.fn()
    for (const type of ['click', 'pointerdown', 'touchstart', 'mousedown']) player.iframe.addEventListener(type, reached)
    const overlay = byId(wrapper, 'deck-overlay').element as HTMLElement
    for (const type of ['click', 'pointerdown', 'touchstart', 'mousedown']) {
      overlay.dispatchEvent(new Event(type, { bubbles: true, cancelable: true }))
    }
    expect(reached).not.toHaveBeenCalled()
    expect(player.callsOf('playVideo')).toHaveLength(0)
  })

  it('Play seeks to the clip start, plays, sends play and pauses after 30 s (T18)', async () => {
    vi.useFakeTimers()
    const { wrapper, player, socket } = await openDj(betting('dj', { turn: 2 }))
    await byId(wrapper, 'play-button').trigger('click')
    expect(player.callsOf('seekTo')[0]).toEqual(['seekTo', 42, true])
    expect(player.callsOf('playVideo')).toHaveLength(1)
    expect(socket.messages('play')).toEqual([{ type: 'play', turn: 2 }])
    await vi.advanceTimersByTimeAsync(29_999)
    expect(player.callsOf('pauseVideo')).toHaveLength(0)
    await vi.advanceTimersByTimeAsync(1)
    expect(player.callsOf('pauseVideo')).toHaveLength(1)
  })

  it('Replay seeks back to the start and plays again after 5 s (T20)', async () => {
    vi.useFakeTimers()
    const { wrapper, player, socket } = await openDj(betting('dj', { turn: 2 }))
    await byId(wrapper, 'play-button').trigger('click')
    await push(socket, clip('dj', { turn: 2 }))
    await vi.advanceTimersByTimeAsync(5000)
    await byId(wrapper, 'replay-button').trigger('click')
    expect(player.callsOf('seekTo')).toHaveLength(2)
    expect(player.callsOf('seekTo')[1]).toEqual(['seekTo', 42, true])
    expect(player.callsOf('playVideo')).toHaveLength(2)
    // the first 30 s timer is gone: the new clip runs a full 30 s from the replay
    await vi.advanceTimersByTimeAsync(25_000)
    expect(player.callsOf('pauseVideo')).toHaveLength(0)
    await vi.advanceTimersByTimeAsync(5000)
    expect(player.callsOf('pauseVideo')).toHaveLength(1)
    expect(socket.messages('play')).toHaveLength(1)
  })

  it.each([100, 101, 150])('shows the fallback link and Next song after player error %i (T21)', async (code) => {
    const { wrapper, player, socket } = await openDj(clip('dj', { turn: 3 }))
    player.emitError(code)
    await settle()
    const link = byId(wrapper, 'fallback-link')
    expect(link.attributes('href')).toBe('https://music.youtube.com/search?q=Toto+Africa')
    expect(link.attributes('target')).toBe('_blank')
    expect(link.attributes('rel')).toContain('noopener')
    await byId(wrapper, 'next-song-button').trigger('click')
    expect(socket.messages('next_song')).toEqual([{ type: 'next_song', turn: 3 }])
  })

  it('the guesser sees neither the fallback link nor Next song, and loads no player (T21)', async () => {
    const { wrapper } = await openGame(clip('guesser'))
    expect(FakePlayer.instances).toHaveLength(0)
    expect(byId(wrapper, 'fallback-link').exists()).toBe(false)
    expect(byId(wrapper, 'next-song-button').exists()).toBe(false)
  })

  it('loads the next song into the same player and clears the error', async () => {
    const { wrapper, player, socket } = await openDj(clip('dj', { turn: 3 }))
    player.emitError(150)
    await settle()
    const next = clip('dj', { turn: 3 })
    next.song = { ...next.song!, video_id: 'NEWVIDEO001', title: 'Other' }
    await push(socket, next)
    expect(byId(wrapper, 'fallback-link').exists()).toBe(false)
    const loaded = [...player.callsOf('cueVideoById'), ...player.callsOf('loadVideoById')]
    expect(JSON.stringify(loaded)).toContain('NEWVIDEO001')
  })

  it('keeps song data behind Peek until the reveal', async () => {
    const { wrapper } = await openDj(clip('dj'))
    expect(byId(wrapper, 'song-peek').exists()).toBe(false)
    expect(wrapper.text()).not.toContain('Toto')
    const toggle = byId(wrapper, 'peek-toggle')
    expect(toggle.attributes('aria-expanded')).toBe('false')
    await toggle.trigger('click')
    expect(toggle.attributes('aria-expanded')).toBe('true')
    expect(byId(wrapper, 'song-peek').text()).toContain('Toto')
    expect(byId(wrapper, 'song-peek').text()).toContain('Africa')
    await toggle.trigger('click')
    expect(byId(wrapper, 'song-peek').exists()).toBe(false)
  })
})

describe('Intro sprint stages (T24, R8)', () => {
  const sprint = (stage: number, turn = 4) =>
    clip('dj', {
      turn,
      category: 'intro_sprint',
      stage,
      judge_options: stage >= 3 ? ['correct', 'wrong'] : ['correct'],
      allowed_actions: stage >= 3 ? ['judge', 'next_song'] : ['judge', 'next_stage', 'next_song'],
      song: { ...clip('dj').song!, clip_start_seconds: 0, clip_duration_seconds: [0, 1, 3, 7][stage]! },
    })

  it('plays 1, 3 and 7 seconds from 0, and offers no stage 4', async () => {
    vi.useFakeTimers()
    const { wrapper, player, socket } = await openDj(sprint(1))
    expect(byId(wrapper, 'judge-wrong').exists()).toBe(false)

    await byId(wrapper, 'replay-button').trigger('click')
    expect(player.callsOf('seekTo').at(-1)).toEqual(['seekTo', 0, true])
    await vi.advanceTimersByTimeAsync(999)
    expect(player.callsOf('pauseVideo')).toHaveLength(0)
    await vi.advanceTimersByTimeAsync(1)
    expect(player.callsOf('pauseVideo')).toHaveLength(1)

    await byId(wrapper, 'next-stage-button').trigger('click')
    expect(socket.messages('next_stage')).toEqual([{ type: 'next_stage', turn: 4 }])
    expect(player.callsOf('seekTo').at(-1)).toEqual(['seekTo', 0, true])
    await push(socket, sprint(2))
    await vi.advanceTimersByTimeAsync(2999)
    expect(player.callsOf('pauseVideo')).toHaveLength(1)
    await vi.advanceTimersByTimeAsync(1)
    expect(player.callsOf('pauseVideo')).toHaveLength(2)

    await byId(wrapper, 'next-stage-button').trigger('click')
    await push(socket, sprint(3))
    await vi.advanceTimersByTimeAsync(6999)
    expect(player.callsOf('pauseVideo')).toHaveLength(2)
    await vi.advanceTimersByTimeAsync(1)
    expect(player.callsOf('pauseVideo')).toHaveLength(3)

    expect(byId(wrapper, 'next-stage-button').exists()).toBe(false)
    expect(byId(wrapper, 'judge-wrong').exists()).toBe(true)
    expect(wrapper.text()).toContain(t('deck.stage').replace('{stage}', '3').replace('{total}', '3'))
  })

  it('offers Correct only before stage 3 (G12)', async () => {
    const { wrapper } = await openDj(sprint(2))
    expect(byId(wrapper, 'judge-correct').exists()).toBe(true)
    expect(byId(wrapper, 'judge-wrong').exists()).toBe(false)
  })
})

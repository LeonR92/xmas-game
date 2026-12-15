import type { PlayerView, SquareKind, StateView } from '../../app/types/game'

export const SONG = {
  title: 'Africa',
  artist: 'Toto',
  year: 1982,
  video_id: 'FTQbiNvZqaY',
  fallback_url: 'https://music.youtube.com/search?q=Toto+Africa',
  start_seconds: 42,
  clip_start_seconds: 42,
  clip_duration_seconds: 30,
}

type Phase = StateView['phase']

export function player(seat: number, name: string, position = 0, square: SquareKind = 'start', cassettes = 3): PlayerView {
  return { seat, name, connected: true, position, square_category: square, cassettes, double_dip: false }
}

/** The state the server sends to one seat. Anna is seat 0, Ben is seat 1. */
export function makeState(over: Partial<StateView> = {}): StateView {
  const base: StateView = {
    type: 'state',
    code: 'ABCD',
    you: { seat: 0, role: 'guesser' },
    players: [player(0, 'Anna'), player(1, 'Ben')],
    phase: 'roll',
    turn: 1,
    guesser: 0,
    dj: 1,
    category: null,
    square_category: null,
    last_roll: null,
    stage: null,
    bet: false,
    blizzard_options: null,
    gift_card: null,
    allowed_actions: ['roll'],
    judge_options: [],
    song: null,
    result: null,
    winner: null,
    rematch: [],
    notice: null,
    cassettes_enabled: true,
  }
  return { ...base, ...over }
}

export function asDj(state: StateView): StateView {
  return { ...state, you: { seat: 1, role: 'dj' } }
}

export const lobbyState = (players = 1): StateView =>
  makeState({
    phase: 'waiting',
    turn: 0,
    guesser: null,
    dj: null,
    allowed_actions: [],
    you: { seat: 0, role: null },
    players: [player(0, 'Anna', 0, 'start', 0), ...(players > 1 ? [player(1, 'Ben', 0, 'start', 0)] : [])],
  })

export const rollGuesser = () => makeState()
export const rollDj = () => asDj(makeState({ allowed_actions: [] }))

export function betting(role: 'guesser' | 'dj', over: Partial<StateView> = {}): StateView {
  const players = [player(0, 'Anna', 3, 'artist'), player(1, 'Ben')]
  const guesser = makeState({
    phase: 'betting',
    category: 'artist',
    square_category: 'artist',
    last_roll: 3,
    players,
    allowed_actions: ['bet'],
    ...over,
  })
  return role === 'guesser'
    ? guesser
    : asDj({ ...guesser, allowed_actions: ['play'], song: guesser.song ?? { ...SONG } })
}

export function clip(role: 'guesser' | 'dj', over: Partial<StateView> = {}): StateView {
  const base = betting(role, over)
  return {
    ...base,
    phase: 'clip' as Phase,
    allowed_actions:
      role === 'guesser' ? [] : (over.allowed_actions ?? ['judge', 'next_song']),
    judge_options: role === 'guesser' ? [] : (over.judge_options ?? ['correct', 'wrong']),
    ...over,
  }
}

export function reveal(role: 'guesser' | 'dj', over: Partial<StateView> = {}): StateView {
  const base = clip(role, over)
  return {
    ...base,
    phase: 'reveal',
    allowed_actions: ['continue'],
    judge_options: [],
    song:
      role === 'guesser'
        ? { title: SONG.title, artist: SONG.artist, year: SONG.year }
        : { ...SONG },
    result: { result: 'correct', steps: 2, start: 3, end: 5, cassette_lost: false },
    ...over,
  }
}

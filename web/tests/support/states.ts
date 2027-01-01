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

export function player(seat: number, name: string, position = 0, square: SquareKind = 'start'): PlayerView {
  return { seat, name, connected: true, position, square_category: square, double_dip: false }
}

/** The state the server sends to one seat. Anna is seat 0, Ben is seat 1. The turn starts on the clip. */
export function makeState(over: Partial<StateView> = {}): StateView {
  const base: StateView = {
    type: 'state',
    code: 'ABCD',
    you: { seat: 0, role: 'guesser' },
    players: [player(0, 'Anna'), player(1, 'Ben')],
    phase: 'clip',
    turn: 1,
    guesser: 0,
    dj: 1,
    square_category: 'start',
    gift_card: null,
    allowed_actions: [],
    judge_options: [],
    song: null,
    result: null,
    winner: null,
    rematch: [],
    notice: null,
    liked: false,
    liked_songs: [],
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
    square_category: null,
    allowed_actions: [],
    you: { seat: 0, role: null },
    players: [player(0, 'Anna'), ...(players > 1 ? [player(1, 'Ben')] : [])],
  })

/** The clip phase of a turn on a Song square. The guesser has no song data and no control (R5). */
export function clip(role: 'guesser' | 'dj', over: Partial<StateView> = {}): StateView {
  const guesser = makeState({
    phase: 'clip',
    square_category: 'song',
    players: [player(0, 'Anna', 3, 'song'), player(1, 'Ben')],
    ...over,
  })
  return role === 'guesser'
    ? guesser
    : asDj({
        ...guesser,
        allowed_actions: over.allowed_actions ?? ['judge', 'next_song'],
        judge_options: over.judge_options ?? ['both', 'one', 'none'],
        song: over.song ?? { ...SONG },
      })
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
    result: { result: 'both', steps: 3, start: 3, end: 6 },
    ...over,
  }
}

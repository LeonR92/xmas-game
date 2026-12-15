/** Types of the backend contract (backend/app/game/schema.py). */

export type Category =
  | 'artist'
  | 'title'
  | 'year'
  | 'intro_sprint'
  | 'christmas_bonus'
  | 'blizzard'
  | 'gift_box'

export type SquareKind = Category | 'start' | 'tree'

export type Phase =
  | 'waiting'
  | 'roll'
  | 'blizzard_pick'
  | 'betting'
  | 'clip'
  | 'reveal'
  | 'gift'
  | 'game_over'

export type GiftCard =
  | 'sleigh_boost'
  | 'slippery_ice'
  | 'swap_seats'
  | 'mixtape_thief'
  | 'snowed_in'
  | 'double_dip'
  | 'rewind'

export type ActionName =
  | 'roll'
  | 'choose_category'
  | 'bet'
  | 'play'
  | 'next_stage'
  | 'judge'
  | 'next_song'
  | 'continue'
  | 'rematch'

export type JudgeResult = 'correct' | 'wrong' | 'exact' | 'within_one'

export interface PlayerView {
  seat: number
  name: string
  connected: boolean
  position: number
  square_category: SquareKind
  cassettes: number
  double_dip: boolean
}

export interface DjSong {
  title: string
  artist: string
  year: number
  video_id: string
  fallback_url: string
  start_seconds: number
  clip_start_seconds: number
  clip_duration_seconds: number
}

export interface RevealSong {
  title: string
  artist: string
  year: number
}

export interface MoveResult {
  result: JudgeResult
  steps: number
  start: number
  end: number
  cassette_lost: boolean
}

export interface StateView {
  type?: 'state'
  code: string
  you: { seat: number; role: 'guesser' | 'dj' | null }
  players: PlayerView[]
  phase: Phase
  turn: number
  guesser: number | null
  dj: number | null
  category: Category | null
  square_category: SquareKind | null
  last_roll: number | null
  stage: number | null
  bet: boolean
  blizzard_options: Category[] | null
  gift_card: GiftCard | null
  allowed_actions: ActionName[]
  judge_options: JudgeResult[]
  song: DjSong | RevealSong | null
  result: MoveResult | null
  winner: number | null
  rematch: number[]
  notice: 'no_songs' | null
  cassettes_enabled: boolean
}

export interface Seat {
  code: string
  seat: number
  name: string
  token: string
}

export type ClientAction =
  | { type: 'roll'; turn: number }
  | { type: 'choose_category'; turn: number; category: Category }
  | { type: 'bet'; turn: number; amount: 1 }
  | { type: 'play'; turn: number }
  | { type: 'next_stage'; turn: number }
  | { type: 'judge'; turn: number; result: JudgeResult }
  | { type: 'next_song'; turn: number }
  | { type: 'continue'; turn: number }
  | { type: 'rematch' }

export function isDjSong(song: StateView['song']): song is DjSong {
  return song !== null && 'video_id' in song
}

/** An action before the turn number is added. */
export type ActionDraft = ClientAction extends infer A ? (A extends { turn: number } ? Omit<A, 'turn'> : A) : never

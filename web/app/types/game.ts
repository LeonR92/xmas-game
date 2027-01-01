/** Types of the backend contract (backend/app/game/schema.py). */

export type Category = 'song' | 'christmas_bonus' | 'gift_box'

export type SquareKind = Category | 'start' | 'tree'

export type Phase = 'waiting' | 'clip' | 'reveal' | 'gift' | 'game_over'

export type GiftCard = 'sleigh_boost' | 'double_dip' | 'encore'

export type ActionName = 'judge' | 'give_up' | 'next_song' | 'continue' | 'like' | 'rematch'

export type JudgeResult = 'both' | 'one' | 'none'

export interface PlayerView {
  seat: number
  name: string
  connected: boolean
  position: number
  square_category: SquareKind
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

export interface LikedSong {
  title: string
  artist: string
  year: number
  url: string
}

export interface MoveResult {
  result: JudgeResult | 'gave_up'
  steps: number
  start: number
  end: number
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
  square_category: SquareKind | null
  gift_card: GiftCard | null
  allowed_actions: ActionName[]
  judge_options: JudgeResult[]
  song: DjSong | RevealSong | null
  result: MoveResult | null
  winner: number | null
  rematch: number[]
  notice: 'no_songs' | null
  /** The revealed song is in the own list. */
  liked: boolean
  /** The own list. It holds only songs that were revealed before. */
  liked_songs: LikedSong[]
}

export interface Seat {
  code: string
  seat: number
  name: string
  token: string
}

export type ClientAction =
  | { type: 'judge'; turn: number; result: JudgeResult }
  | { type: 'give_up'; turn: number }
  | { type: 'next_song'; turn: number }
  | { type: 'like'; turn: number; liked: boolean }
  | { type: 'continue'; turn: number }
  | { type: 'rematch' }

export function isDjSong(song: StateView['song']): song is DjSong {
  return song !== null && 'video_id' in song
}

/** An action before the turn number is added. */
export type ActionDraft = ClientAction extends infer A ? (A extends { turn: number } ? Omit<A, 'turn'> : A) : never

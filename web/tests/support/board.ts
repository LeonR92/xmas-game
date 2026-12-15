import type { SquareKind } from '../../app/types/game'

/** The fixed board of the backend (backend/app/game/rules.py): 31 squares, 0 is start, 30 is the tree. */
const layout: SquareKind[] = [
  'artist', 'title', 'year', 'gift_box', 'intro_sprint', 'christmas_bonus', 'artist', 'blizzard', 'title', 'year',
  'intro_sprint', 'gift_box', 'artist', 'christmas_bonus', 'title', 'blizzard', 'year', 'intro_sprint', 'gift_box', 'artist',
  'title', 'blizzard', 'year', 'christmas_bonus', 'gift_box', 'intro_sprint', 'artist', 'title', 'year',
]

export const BOARD: SquareKind[] = ['start', ...layout, 'tree']

import type { SquareKind } from '../../app/types/game'

/** The fixed board of the backend (backend/app/game/rules.py): 31 squares, 0 is start, 30 is the tree. */
const GIFT_BOXES = [4, 11, 18, 24]
const CHRISTMAS = [7, 14, 21, 27]

const layout: SquareKind[] = Array.from({ length: 29 }, (_, i): SquareKind => {
  const square = i + 1
  if (GIFT_BOXES.includes(square)) return 'gift_box'
  if (CHRISTMAS.includes(square)) return 'christmas_bonus'
  return 'song'
})

export const BOARD: SquareKind[] = ['start', ...layout, 'tree']

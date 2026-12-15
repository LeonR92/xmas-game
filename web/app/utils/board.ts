/**
 * Board geometry on a 100 unit wide canvas. The road winds back and forth over five rows
 * of six squares (0 to 29). The Christmas tree (30) stands below the last row.
 * BOARD_TOP is free space above the first row for pieces, string lights and the roofline.
 */
export const BOARD_SIZE = 31
export const TREE_SQUARE = 30
export const COLUMNS = 6
export const CELL = 100 / COLUMNS
export const BOARD_TOP = 11
export const BOARD_HEIGHT = BOARD_TOP + 5 * CELL + 24

export function squarePosition(square: number): { x: number; y: number } {
  if (square >= TREE_SQUARE) return { x: 100 - CELL / 2 - 2, y: BOARD_TOP + 5 * CELL + 7 }
  const row = Math.floor(square / COLUMNS)
  const index = square % COLUMNS
  const column = row % 2 === 0 ? index : COLUMNS - 1 - index
  return { x: CELL * column + CELL / 2, y: BOARD_TOP + CELL * row + CELL / 2 }
}

import { describe, expect, it } from 'vitest'
import { BOARD_SIZE, squarePosition } from '../../app/utils/board'

describe('board geometry', () => {
  it('has 31 distinct positions in a winding road', () => {
    const all = Array.from({ length: BOARD_SIZE }, (_, i) => squarePosition(i))
    expect(all).toHaveLength(31)
    expect(new Set(all.map((p) => `${p.x},${p.y}`)).size).toBe(31)
  })

  it('keeps consecutive squares adjacent so the road is continuous', () => {
    for (let i = 1; i < BOARD_SIZE; i++) {
      const a = squarePosition(i - 1)
      const b = squarePosition(i)
      expect(Math.hypot(a.x - b.x, a.y - b.y)).toBeLessThan(26)
    }
  })

  it('puts every square inside the 0..100 board width', () => {
    for (let i = 0; i < BOARD_SIZE; i++) {
      const p = squarePosition(i)
      expect(p.x).toBeGreaterThan(0)
      expect(p.x).toBeLessThan(100)
    }
  })
})

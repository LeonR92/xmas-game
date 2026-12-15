import type { SquareKind } from '~/types/game'
import { request } from './http'

/** The fixed board: index 0 is "start", index 30 is "tree". */
export async function fetchBoard(): Promise<SquareKind[]> {
  const { squares } = await request<{ squares: SquareKind[] }>('/api/board')
  return squares
}

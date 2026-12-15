import { fetchBoard } from '~/services/boardService'
import type { SquareKind } from '~/types/game'

/** The 31 squares, loaded once. Loading, error with retry and success are all visible. */
export function useBoard() {
  const squares = useState<SquareKind[] | null>('board-squares', () => null)
  const status = useState<'idle' | 'loading' | 'error' | 'ready'>('board-status', () => 'idle')

  async function load(force = false) {
    if (status.value === 'loading' || (status.value === 'ready' && !force)) return
    status.value = 'loading'
    try {
      squares.value = await fetchBoard()
      status.value = 'ready'
    } catch {
      status.value = 'error'
    }
  }

  return { squares, status, load }
}

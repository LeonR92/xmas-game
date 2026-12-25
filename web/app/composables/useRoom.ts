import type { Era } from '~/utils/eras'
import { ApiError } from '~/services/apiError'
import { createRoom, joinRoom } from '~/services/roomService'
import type { Seat } from '~/types/game'
import { forgetSeat, loadSeat, saveSeat } from '~/utils/seatStorage'
import { cleanCode, cleanName } from '~/utils/validation'

export type RoomStatus = 'idle' | 'loading' | 'error'

/** This device's seat in a room. HTTP goes through roomService. */
export function useRoom() {
  const session = useState<Seat | null>('room-session', () => null)
  const status = useState<RoomStatus>('room-status', () => 'idle')
  const error = useState<string | null>('room-error', () => null)

  async function run(call: () => Promise<Seat>): Promise<Seat | null> {
    if (status.value === 'loading') return null
    status.value = 'loading'
    error.value = null
    try {
      const seat = await call()
      saveSeat(seat)
      session.value = seat
      status.value = 'idle'
      return seat
    } catch (caught) {
      error.value = caught instanceof ApiError ? caught.code : 'generic'
      status.value = 'error'
      return null
    }
  }

  const create = (name: string, era: Era) => run(() => createRoom(cleanName(name), era))
  const join = (code: string, name: string) => run(() => joinRoom(cleanCode(code), cleanName(name)))

  function restore(code: string): Seat | null {
    const seat = loadSeat(code)
    session.value = seat
    return seat
  }

  function leave(code: string) {
    forgetSeat(code)
    session.value = null
  }

  function clearError() {
    error.value = null
    status.value = 'idle'
  }

  return { session, status, error, create, join, restore, leave, clearError }
}
